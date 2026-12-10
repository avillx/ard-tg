import logging
from typing import TYPE_CHECKING

import telebot

from ardtg.ard_api import Client
from ardtg.ard_api_adapter.activity import AgentAPIActivityRepoAdapter
from ardtg.ard_api_adapter.chat import AgentAPIChatAdapter
from ardtg.ard_api_adapter.consolidaton import AgentAPIConsolidationAdapter
from ardtg.ard_api_adapter.interruption import AgentAPIInterruptionAdapter
from ardtg.ard_api_adapter.mcp import AgentAPIMCPListAdapter
from ardtg.ard_api_adapter.profile import AgentAPIProfileAdapter
from ardtg.ard_api_adapter.session import AgentAPINewSessionAdapter
from ardtg.ard_api_adapter.task import AgentAPITaskListAdapter
from ardtg.ard_api_adapter.tool import AgentAPIToolExecutorAdapter
from ardtg.build.runtime import AppRuntime, PlaceholderNotifier
from ardtg.domain.activity import TodayActivity
from ardtg.domain.attach import AttachService
from ardtg.domain.consolidation import ConsolidatorStatus
from ardtg.domain.contacts import ContactService
from ardtg.domain.profile import ProfileService
from ardtg.domain.session import SessionService, SystemTime
from ardtg.server.ardtg_server import ARDTGHTTPServer
from ardtg.storage.contacts import ContactJSONStorage
from ardtg.storage.filestorage import FileStorage, resolve_repo_folder_path, resolve_tmp_path
from ardtg.telegram.exception_handler import TelebotExceptionHandler
from ardtg.telegram.handler_activity import ActivityHandler
from ardtg.telegram.handler_consolidation import ConsolidationHandler
from ardtg.telegram.handler_general_message import GeneralMessageHandler
from ardtg.telegram.handler_interrupt import InterruptHandler
from ardtg.telegram.handler_mcp import MCPHandler
from ardtg.telegram.handler_new_session import NewSessionHandler
from ardtg.telegram.handler_profile import SetProfileHandler, ShowProfileHandler
from ardtg.telegram.handler_tasks import TasksHandler
from ardtg.telegram.middleware import (
    LoggingMiddleware,
    UserContactKeeper,
    UserWhitelistMiddleware,
)
from ardtg.telegram.notifier import StatusTelegramNotifier
from ardtg.telegram.sender import TelegramMessangeSenderBot
from ardtg.telegram.service import TELEGRAM_GUIDE, TelegramHandler, TelegramService
from ardtg.telegram.tools_file import FSToolsFactory
from ardtg.telegram.tools_reaction import SetReactionToolsFactory
from ardtg.telegram.tools_stickers import StickerToolsFactory

if TYPE_CHECKING:
    from ardtg.build.config import Config
    from ardtg.telegram.handler_general_message import TelegramToolFactory


def build_app_runtime(cfg: Config) -> AppRuntime:

    logger = logging.getLogger("App")

    bot = telebot.TeleBot(
        token=cfg.telegram_token,
        parse_mode="MarkdownV2",
        num_threads=4,
        use_class_middlewares=True,
        exception_handler=TelebotExceptionHandler(),
    )

    # set up logging
    bot.setup_middleware(
        LoggingMiddleware(
            bot=bot,
            logger=logger,
        ),
    )

    ardtg_repos_folder = FileStorage(
        storage_path=resolve_repo_folder_path(cfg.agent_datapath),
        logger=logger,
    )

    contact_service = ContactService(
        repo=ContactJSONStorage(_storage=ardtg_repos_folder),
        logger=logger,
    )

    if len(cfg.allowed_chats) > 0:
        bot.setup_middleware(
            UserWhitelistMiddleware(
                allowed_chats=cfg.allowed_chats,
                logger=logger,
            ),
        )

    bot.setup_middleware(
        UserContactKeeper(
            contact_sink=contact_service,
            logger=logger,
        ),
    )

    agent_api_client = Client(base_url=cfg.agent_url)

    profile_repo = AgentAPIProfileAdapter(agent_client=agent_api_client)

    profile_service = ProfileService(
        profile_repo=profile_repo,
        logger=logger,
    )

    interruptor = AgentAPIInterruptionAdapter(
        client=agent_api_client,
        logger=logger,
    )

    new_agent_session = AgentAPINewSessionAdapter(agent_client=agent_api_client)

    session_service = SessionService(
        profile_statement=profile_service,
        life_time=cfg.session_life_time,
        instruction=TELEGRAM_GUIDE,
        logger=logger,
        session_creator=new_agent_session,
        interruptor=interruptor,
        time=SystemTime(),
    )

    user_attachments_storage = FileStorage(
        logger=logger,
        storage_path=resolve_tmp_path(cfg.agent_datapath),
    )

    # the chat and the consolidator need each other's status, the glue object
    # breaks the cycle
    consolidation_status = ConsolidatorStatus()

    chat = AgentAPIChatAdapter(
        agent_url=cfg.agent_url,
        agent_client=agent_api_client,
        session_statement=session_service,
        consolidation_status=consolidation_status,
        interruptor=interruptor,
        logger=logger,
    )

    consolidation_streamer = AgentAPIConsolidationAdapter(
        client=agent_api_client,
        agent_url=cfg.agent_url,
        chat_status=chat,
        logger=logger,
    )

    consolidation_status.set_consolidator(consolidation_streamer)

    tasks_list = AgentAPITaskListAdapter(
        client=agent_api_client,
        logger=logger,
    )

    mcp_repo = AgentAPIMCPListAdapter(
        client=agent_api_client,
        logger=logger,
    )

    activity_repo = AgentAPIActivityRepoAdapter(
        client=agent_api_client,
        logger=logger,
    )

    today_activity = TodayActivity(
        repo=activity_repo,
    )

    tool_executor = AgentAPIToolExecutorAdapter(
        client=agent_api_client,
        logger=logger,
    )

    tool_factories: list[TelegramToolFactory] = [
        FSToolsFactory(cfg.agent_datapath),
        SetReactionToolsFactory(),
    ]
    if cfg.sticker_pack is not None:
        tool_factories.append(
            StickerToolsFactory(
                sticker_pack_name=cfg.sticker_pack,
                logger=logger,
            ),
        )

    telegram_handlers: list[TelegramHandler] = [
        InterruptHandler(interruptor=chat),
        TasksHandler(task_list_service=tasks_list),
        MCPHandler(mcp_list=mcp_repo),
        ActivityHandler(today_activity=today_activity),
        NewSessionHandler(
            interruptor=interruptor,
            session_dropper=session_service,
        ),
        ConsolidationHandler(
            consolidator=consolidation_streamer,
            logger=logger,
        ),
        ShowProfileHandler(profile_list=profile_service),
        SetProfileHandler(profile_setter=profile_service),
        GeneralMessageHandler(
            chat=chat,
            tool_factories=tool_factories,
            storage=user_attachments_storage,
            tool_executor=tool_executor,
            logger=logger,
        ),
    ]

    telegram_service = TelegramService(
        handlers=telegram_handlers,
        bot=bot,
    )

    telegram_messanger_bot = TelegramMessangeSenderBot(bot=bot)

    attachment_service = AttachService(
        session_definer=session_service,
        contact_checker=contact_service,
        sender=telegram_messanger_bot,
        logger=logger,
    )

    notifier = PlaceholderNotifier(logger)
    if cfg.notify_chat_id is not None:
        notifier = StatusTelegramNotifier(
            bot=bot,
            notify_chat_id=cfg.notify_chat_id,
            logger=logger,
        )

    ardtg_http_server = ARDTGHTTPServer(cfg.webhook_url, logger)
    ardtg_http_server.init_routes(
        attacher=attachment_service,
        bot=bot,
        contact_storage=contact_service,
    )

    return AppRuntime(
        server=ardtg_http_server,
        telegram_service=telegram_service,
        ardtg_repos_folder=ardtg_repos_folder,
        notifier=notifier,
        bot=bot,
        logger=logger,
    )

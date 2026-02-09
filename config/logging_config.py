import logging
import sys

from logging.handlers import RotatingFileHandler


def load_logging():

    # error to file loggers
    file_error = '\n\n[{asctime}] - {filename}:{lineno} - {funcName}' \
                ' - {message} {exc_info}'

    error_formater = logging.Formatter(fmt=file_error, style='{')

    mailing_handler = RotatingFileHandler('log_journal/mailing.log',
                                          maxBytes=30*1024*1024,
                                          backupCount=3)
    mailing_handler.setFormatter(error_formater)
    mailing_handler.setLevel(logging.ERROR)
    mail_logger = logging.getLogger('mail_err')
    mail_logger.addHandler(mailing_handler)
    mail_logger.propagate = False
    mail_logger.setLevel(logging.ERROR)

    alchemy_handler = RotatingFileHandler('log_journal/alchemy.log',
                                          maxBytes=30*1024*1024,
                                          backupCount=3)
    alchemy_handler.setFormatter(error_formater)
    alchemy_handler.setLevel(logging.ERROR)
    alchemy_logger = logging.getLogger('alchemy_err')
    alchemy_logger.addHandler(alchemy_handler)
    alchemy_logger.propagate = False
    alchemy_logger.setLevel(logging.ERROR)

    base_handler = RotatingFileHandler('log_journal/base.log',
                                       maxBytes=30*1024*1024,
                                       backupCount=3)
    base_handler.setFormatter(error_formater)
    base_handler.setLevel(logging.ERROR)
    base_logger = logging.getLogger('base_err')
    base_logger.addHandler(base_handler)
    base_logger.propagate = False
    base_logger.setLevel(logging.ERROR)

    # program load console logger
    console_info = '[{asctime}] - {message}'
    info_formater = logging.Formatter(fmt=console_info,
                                      datefmt='%Y-%m-%d %H:%M:%S',
                                      style='{')

    info_handler = logging.StreamHandler(sys.stdout)
    info_handler.setFormatter(info_formater)
    info_handler.setLevel(logging.INFO)
    info_logger = logging.getLogger('program_load')
    info_logger.addHandler(info_handler)
    info_logger.propagate = False
    info_logger.setLevel(logging.INFO)

    # handler's debug consol handler
    console_debug = '-----------> {funcName} - {filename} - {message}'
    debug_formater = logging.Formatter(fmt=console_debug, style='{')
    debug_handler = logging.StreamHandler(sys.stdout)
    debug_handler.setFormatter(debug_formater)
    debug_handler.setLevel(logging.INFO)
    debug_logger = logging.getLogger('debug')
    debug_logger.addHandler(debug_handler)
    debug_logger.propagate = False
    debug_logger.setLevel(logging.INFO)

    info_logger.info('Logging is configured')

import logging
import sys
import os

from logging.handlers import RotatingFileHandler


mailing_format = '[{asctime}] {message} {exc_info} \n\n'

base_format = '\n\n[{asctime}] - {filename}:{lineno} - {funcName}' \
              ' - {message} {exc_info}'

console_format = '-----------> {funcName} - {filename} - {message}'


mailing_formater = logging.Formatter(fmt=mailing_format, style='{')
base_formater = logging.Formatter(fmt=base_format, style='{')
console_formater = logging.Formatter(fmt=console_format, style='{')

mailing_handler = RotatingFileHandler('log_journal/mailing.log',
                                      maxBytes=30*1024*1024,
                                      backupCount=5)

alchemy_handler = RotatingFileHandler('log_journal/alchemy.log',
                                      maxBytes=30*1024*1024,
                                      backupCount=5)

base_handler = RotatingFileHandler('log_journal/base.log',
                                   maxBytes=30*1024*1024,
                                   backupCount=5)

console_handler = logging.StreamHandler(sys.stdout)


mailing_handler.setFormatter(mailing_formater)
alchemy_handler.setFormatter(base_formater)
base_handler.setFormatter(base_formater)
console_handler.setFormatter(console_formater)

log_lvl = os.getenv('LOG_LVL')
console_handler.setLevel(log_lvl)

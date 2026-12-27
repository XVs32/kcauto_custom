from abc import ABC
from time import strftime
from datetime import datetime, timedelta
import os
import sys
import io

import args.args_core as arg


class Log(ABC):
    CLR_MSG = "\033[94m"
    CLR_SUCCESS = "\033[92m"
    CLR_WARNING = "\033[93m"
    CLR_ERROR = "\033[91m"
    CLR_END = "\033[0m"

    log_file = None

    _enabled = False

    @classmethod
    def init(cls):

        cls.enabled = True

        # Force stdout to use UTF-8
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

        # YY/mm/dd H:M:S
        dt_string = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        cls.log_file = open("log/" + dt_string + ".log", "w", encoding="utf-8")

    @classmethod
    def remove_old_logs(cls, keep_days):
        """Remove the logs older than keep_days, and files not named like a log.

        Args:
            keep_days (int): number of days to keep a log.
        """
        directory = "log"
        oldest = datetime.now() - timedelta(days=keep_days)

        for filename in os.listdir(directory):
            path = os.path.join(directory, filename)
            if not os.path.isfile(path):
                continue
            try:
                # Remove the '.log' extension
                is_old = datetime.strptime(filename[:-4], "%Y-%m-%d-%H-%M-%S") <= oldest
            except ValueError:
                is_old = True
            if is_old:
                os.remove(path)

    @property
    def enabled(self):
        """Indicates whether or not the module is enabled."""
        return self._enabled

    @enabled.setter
    def enabled(cls, value):
        if type(value) is not bool:
            raise TypeError(f"Enabled setting for module Log is not a bool.")
        cls._enabled = value

    @staticmethod
    def _log_format(msg):
        """Method to add a timestamp to a log message.

        Args:
            msg (str): log message.

        Returns:
            str: log message with timestamp appended.
        """
        return f"[{strftime('%Y-%m-%d %H:%M:%S')}] {msg}"

    @classmethod
    def log_msg(cls, msg):
        """Method to print a log message to the console, with the 'msg' colors.

        Args:
            msg (str): log message.
        """
        if not cls.enabled:
            return

        print(f"{cls.CLR_MSG}{cls._log_format(msg)}{cls.CLR_END}", flush=True)
        cls.log_file.write(f"[INFO]{cls._log_format(msg)}\n")
        cls.log_file.flush()

    @classmethod
    def log_success(cls, msg):
        """Method to print a log message to the console, with the 'success'
        colors.

        Args:
            msg (str): log message.
        """
        if not cls.enabled:
            return

        print(f"{cls.CLR_SUCCESS}{cls._log_format(msg)}{cls.CLR_END}", flush=True)
        cls.log_file.write(f"[SUCCESS]{cls._log_format(msg)}\n")
        cls.log_file.flush()

    @classmethod
    def log_warn(cls, msg):
        """Method to print a log message to the console, with the 'warning'
        colors.

        Args:
            msg (str): log message.
        """
        if not cls.enabled:
            return

        print(f"{cls.CLR_WARNING}{cls._log_format(msg)}{cls.CLR_END}", flush=True)
        cls.log_file.write(f"[WARNING]{cls._log_format(msg)}\n")
        cls.log_file.flush()

    @classmethod
    def log_error(cls, msg):
        """Method to print a log message to the console, with the 'error'
        colors.

        Args:
            msg (str): log message.
        """
        if not cls.enabled:
            return

        print(f"{cls.CLR_ERROR}{cls._log_format(msg)}{cls.CLR_END}", flush=True)
        cls.log_file.write(f"[ERROR]{cls._log_format(msg)}\n")
        cls.log_file.flush()

    @classmethod
    def log_debug_1(cls, msg):
        """Method to print a debug log message to the console. Only prints if
        the debug flag is set to True.

        Args:
            msg (str): log message.
        """
        if not cls.enabled:
            return

        if arg.args.parsed_args != None and arg.args.parsed_args.debug_output:
            print(cls._log_format(msg), flush=True)

        cls.log_file.write(f"[DEBUG]{cls._log_format(msg)}\n")
        cls.log_file.flush()

    @classmethod
    def log_debug_2(cls, msg):
        """Method to print a debug log message to the console. Only prints if
        the debug flag is set to True.

        Args:
            msg (str): log message.
        """
        if not cls.enabled:
            return

        if arg.args.parsed_args != None and arg.args.parsed_args.debug_output:
            print(cls._log_format(msg), flush=True)

            cls.log_file.write(f"[DEBUG]{cls._log_format(msg)}\n")
            cls.log_file.flush()

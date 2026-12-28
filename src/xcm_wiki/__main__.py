"""
Blueprint XCM Wiki Generator

"""
# System
import logging
import logging.config
import sys
import argparse
from pathlib import Path
import atexit

# MX
from xcm_wiki.domain import Domain
from xcm_wiki import version

_logpath = Path("xcm_wiki.log")
_progname = 'Blueprint Class Model Wiki Generator'

def clean_up():
    """Normal and exception exit activities"""
    _logpath.unlink(missing_ok=True)


def get_logger():
    """Initiate the logger"""
    log_conf_path = Path(__file__).parent / 'log.conf'  # Logging configuration is in this file
    logging.config.fileConfig(fname=log_conf_path, disable_existing_loggers=False)
    return logging.getLogger(__name__)  # Create a logger for this module


# Configure the expected parameters and actions for the argparse module
def parse(cl_input):
    parser = argparse.ArgumentParser(description=_progname)
    parser.add_argument('-d', '--domain', action='store',
                        help='Domain folder containing a <subsystem>/class-model/*.xcm file for each subsystem')
    parser.add_argument('-w', '--wikipath', action='store',
                        help='Where to generate the markdown files. Directory created if it does not exist.')
    parser.add_argument('-u', '--url', action='store',
                        help='Web location of the domain folder. Adds links to each class diagram and model text.')
    parser.add_argument('-D', '--debug', action='store_true',
                        help='Parser debug mode -- outputs parse diagnostics to pdf files')
    parser.add_argument('-L', '--log', action='store_true',
                        help='Generate a diagnostic log file')
    parser.add_argument('-V', '--version', action='store_true',
                        help='Print the current version of the wiki generator app')
    args = parser.parse_args(cl_input)
    if args.domain and not args.wikipath:
        parser.error('a wiki directory (-w) is required to process a domain')
    return args


def main():
    # Start logging
    logger = get_logger()
    logger.info(f'{_progname} version: {version}')

    # Parse the command line args
    args = parse(sys.argv[1:])

    if not args.log:
        # If no log file is requested, remove the log file before termination
        atexit.register(clean_up)

    if args.version:
        # Just print the version and quit
        print(f'{_progname} version: {version}')
        sys.exit(0)

    # Domain specified
    if args.domain:
        Domain(domain_dir=args.domain, wiki_dir=args.wikipath, source_url=args.url, debug=args.debug)

    logger.info("No problemo")  # We didn't die on an exception, basically
    # print("\nNo problemo")


if __name__ == "__main__":
    main()

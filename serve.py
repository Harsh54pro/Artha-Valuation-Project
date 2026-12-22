"""Start the site: python serve.py, then open http://127.0.0.1:8741/company
Share it with people you know, behind a password: python serve.py --share (see docs/SHARING.md)"""
import sys

if __name__ == '__main__':
    if '--share' in sys.argv: from artha.share import main
    else: from artha.serve import main
    main()

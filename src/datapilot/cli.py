import argparse

from .runtime import Session


def main() -> None:
    p = argparse.ArgumentParser(prog="datapilot", description="Multi-agent data analyst")
    p.add_argument("question", help='e.g. "Which region drove the Q3 revenue dip? File: sales.csv"')
    args = p.parse_args()
    print(Session().ask(args.question))


if __name__ == "__main__":
    main()

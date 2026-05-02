import json
import click
from .models import load_model
from .sync import run


@click.group()
def cli():
    pass


@cli.command("run")
@click.option("--model", "model_path", required=True, type=click.Path(exists=True))
def run_cmd(model_path: str):
    m = load_model(model_path)
    out = run(m)
    click.echo(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    cli()

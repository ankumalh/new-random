# Multi-Port AO Eval Startup

Use this setup for autoresearch benchmark runs that need two isolated AO processes.

## Prepare Isolated AO Homes

Run from `/Users/thirumalaivm/Documents/eds/aem-agents/aem-aia-extensions`:

```sh
AO_CANON=/Users/thirumalaivm/Documents/eds/aem-agents/ao/.ao

for port in 8080 8088; do
  home=/tmp/ao-home-$port
  rm -rf "$home"
  mkdir -p "$home"/memory "$home"/logs "$home"/blobs "$home"/web-cache

  ln -s "$AO_CANON/manifests" "$home/manifests"
  ln -s "$AO_CANON/prompts" "$home/prompts"
  ln -s "$AO_CANON/overrides" "$home/overrides"
  ln -s "$AO_CANON/plugins" "$home/plugins"
  ln -s "$AO_CANON/marketplaces" "$home/marketplaces"
  ln -s "$AO_CANON/config.yaml" "$home/config.yaml"
  ln -s "$AO_CANON/marketplace_groups.yaml" "$home/marketplace_groups.yaml"
done
```

Each AO process gets its own `memory`, `logs`, `blobs`, and `web-cache` directories. Static AO configuration stays in sync through symlinks to the canonical `.ao` directory.

## Start AO Servers

Start the first AO server in one terminal:

```sh
cd /Users/thirumalaivm/Documents/eds/aem-agents/ao
set -a
source .env
set +a
AO_HOME_DIR=/tmp/ao-home-8080 \
AGENT_AO_HOME=/tmp/ao-home-8080 \
AGENT_API_PORT=8080 \
AGENT_TOKEN_VALIDATION_ENABLED=false \
AGENT_MANIFEST=aem-aia \
AGENT_MAX_TOOL_CALLS=30 \
make server
```

Start the second AO server in another terminal:

```sh
cd /Users/thirumalaivm/Documents/eds/aem-agents/ao
set -a
source .env
set +a
AO_HOME_DIR=/tmp/ao-home-8088 \
AGENT_AO_HOME=/tmp/ao-home-8088 \
AGENT_API_PORT=8088 \
AGENT_TOKEN_VALIDATION_ENABLED=false \
AGENT_MANIFEST=aem-aia \
AGENT_MAX_TOOL_CALLS=30 \
make server
```

`AGENT_MAX_TOOL_CALLS=30` is part of the eval loop design and should stay set for autoresearch runs.

## Reset Memory Before Each Run

Each AO process persists its conversation/episode store to
`/tmp/ao-home-<port>/memory/memory.local.json` (loaded at startup, write-through on every
write). Delete these **while the servers are stopped**, then restart the servers, so each
benchmark starts from a clean state. Deleting them while a server is running has no effect —
the in-memory store is rewritten on the next write.

```sh
# Stop the AO servers first (Ctrl-C in each terminal), then:
rm -f /tmp/ao-home-8080/memory/memory.local.json /tmp/ao-home-8088/memory/memory.local.json
# ...then start the AO servers again (see above) before running the eval.
```

## Run The Eval

Run from `/Users/thirumalaivm/Documents/eds/aem-agents/aem-aia-extensions`:

```sh
python3 plugins/practitioner/discovery/skills/evals/eval_openapi_queries.py \
  --benchmark plugins/practitioner/discovery/skills/evals/query_corpus.openapi.json \
  --output plugins/practitioner/discovery/skills/evals/eval_results.json \
  --failed-output plugins/practitioner/discovery/skills/evals/failed_tests.json \
  --ports 8080,8088 \
  --max-parallel 10
```

The eval runner routes each case to a port by trailing numeric test ID modulo. With `--ports 8080,8088 --max-parallel 10`, each AO process receives at most 5 concurrent cases, and a freed slot on one port is refilled only from cases assigned to that same port.

If startup shows plugin-cache or marketplace git races, pre-warm the plugin cache before the benchmark or copy `plugins` and `marketplaces` into each `/tmp/ao-home-*` directory instead of symlinking them.

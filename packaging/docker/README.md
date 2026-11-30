# Run PS2 Servers Edge in Docker

The image serves a games directory over UDPFS in read-only mode. It runs as UID
and GID `65532` on Linux amd64 and arm64. The mounted directory and its contents
must be readable by that user, and directories must be traversable.

The standard image serves CHD over UDPFS alongside ISO, CSO, and ZSO. It
provides a decoded `.chd.iso` view and, for supported raw CD CHD v5 tracks,
virtual `.cue` and `.bin` files. The BIN contains 2352-byte sectors without
subchannel data. Direct opens of a `.chd` path serve the original container.
See the [Edge compression matrix](../../docs/EDGE.md#compression-matrix).

## Run a release image

Use a published version tag from the
[Edge container package](https://github.com/NathanNeurotic/PS2-Servers/pkgs/container/ps2-servers-edge).
Replace `vX.Y.Z` with that tag and `/path/to/games` with your host games directory.

```sh
docker run -d --name ps2-edge --restart unless-stopped --network host \
  --mount type=bind,src=/path/to/games,dst=/games,readonly \
  ghcr.io/nathanneurotic/ps2-servers-edge:vX.Y.Z
```

Use Linux host networking so the server receives PS2 broadcast discovery on
UDP `62966`. The server uses UDP `62967` for data. Keep both ports available on
the Docker host and permit them on the LAN firewall. Docker ignores `-p` flags
in host network mode. Bridge networks can publish both UDP ports for unicast,
but ordinary PS2 broadcast discovery needs a network path to the container.

`docker logs ps2-edge` shows the addresses and ports the server bound. The
image's health check verifies that the binary runs. Use your PS2 to check that
the share is discoverable and that it can open a game.

The image accepts the `PORT`, `DATA_PORT`, `PROTOCOL_MODE`, `PEER_TIMEOUT`, and
`LOG_FORMAT` environment variables. Keep discovery on `62966` for stock PS2
clients.

## Docker Compose on QNAP or Linux

Choose a published tag from either registry.

- `ghcr.io/treyturner/ps2-servers-edge:vX.Y.Z`
- `forgejo.treyturner.info/treyturner/ps2-servers-edge:vX.Y.Z`

Save this as `compose.yaml` and point the bind source at your game library.

```yaml
services:
  edge:
    image: ghcr.io/treyturner/ps2-servers-edge:vX.Y.Z
    restart: unless-stopped
    network_mode: host
    user: "65532:65532"
    read_only: true
    volumes:
      - type: bind
        source: /path/to/games
        target: /games
        read_only: true
```

Run `docker compose up -d`. Keep UDP `62966` (broadcast discovery) and
`62967` (data) available on the host and allowed on the LAN. Host networking
uses those ports directly. Grant numeric UID/GID `65532:65532` read access
to the files and traversal access to the directories, using the NAS share's
permissions or ACLs. Use a numeric `user` override if your share requires a
different non-root identity.

PS2 DVD CHDs are available as virtual `.chd.iso` files. Supported raw CD
CHDs also appear as a virtual same-stem CUE/BIN pair for RiptOPL clients that
read those formats.

## Set up on Unraid

In **Docker → Add Container**, set **Repository** to
`ghcr.io/nathanneurotic/ps2-servers-edge:vX.Y.Z` using a published version tag.
Set **Network Type** to **Host**. Add a read-only path mapping from your games
share on the host, such as `/mnt/user/ps2-games`, to `/games` in the container.
Check the container log and confirm discovery on the PS2.

## Build from source

Run this from the repository root, then use the same run command with
`ps2servers-edge:local` as the image.

```sh
docker build -f packaging/docker/Dockerfile.edge -t ps2servers-edge:local .
```

The image uses a single musl-linked executable in `scratch`, with libchdr
and its codecs linked statically. The builder uses the same libchdr pin as
the Desktop/Core packaging script. Buildx needs QEMU registered for any
non-native target platform.

## Fork publication

Pull requests into `main` qualify amd64 and arm64. Pushes to the fork's
`main` qualify and publish the same image index to both registries under
`v<VERSION>-dev.<FULL_SHA>`. The version comes from the project's release
metadata and the image records the full commit SHA.

Run **Promote image** from `main` with a published development tag to apply
its canonical version tag in both registries. Select **is-latest** to update
`latest` in the same operation. Promotion verifies and retags the existing
index and both of its platform manifests.

GHCR authentication uses the workflow's `GITHUB_TOKEN` and package write
access. Forgejo uses the `FORGEJO_REGISTRY_TOKEN` secret with package write
access and the optional `FORGEJO_REGISTRY_USERNAME` variable, which defaults
to the GitHub repository owner. Set package visibility to public in each
registry to enable anonymous pulls.

The image includes licenses in `/licenses`. The notices for Zstandard 1.5.7,
its bundled xxHash 0.8.2, and musl 1.2.6 come from their upstream source trees.
[Zstandard license](https://github.com/facebook/zstd/blob/v1.5.7/LICENSE) ·
[xxHash license](https://github.com/Cyan4973/xxHash/blob/v0.8.2/LICENSE) ·
[musl copyright](https://git.musl-libc.org/cgit/musl/tree/COPYRIGHT?h=v1.2.6)

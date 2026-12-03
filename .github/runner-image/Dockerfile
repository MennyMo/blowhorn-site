# Runner image for the blowhorn-staging-runners ARC scale set (staging cluster,
# ci-runners namespace). Bakes the toolchain the product CI installs on every job
# today (apt packages, the pinned Rust toolchain, node/pnpm, sccache) so those
# install steps drop out of the hot path. No product source is copied in.
#
# Built and pushed to ghcr.io by .github/workflows/runner-image.yml. Bump the
# ARG pins here to move a tool version; the Rust channel must match
# engine/rust/rust-toolchain.toml in blowhorn-ai/blowhorn (1.99.1).
FROM ghcr.io/actions/actions-runner:2.338.2

USER root

# apt: what ci.yml's staging-runner-python action installs (make, build-essential,
# lsof) plus jq and libatomic1 (the desktop job's pnpm binary needs libatomic.so.1).
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       make \
       lsof \
       jq \
       libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# GitHub CLI, pinned release tarball.
ARG GH_VERSION=2.106.0
RUN curl -fsSL -o /tmp/gh.tar.gz \
      "https://github.com/cli/cli/releases/download/v${GH_VERSION}/gh_${GH_VERSION}_linux_amd64.tar.gz" \
    && tar -xzf /tmp/gh.tar.gz -C /tmp \
    && install -m 0755 "/tmp/gh_${GH_VERSION}_linux_amd64/bin/gh" /usr/local/bin/gh \
    && rm -rf /tmp/gh.tar.gz "/tmp/gh_${GH_VERSION}_linux_amd64"

# sccache, same version and sha256 pin as the product repo's
# .github/actions/staging-runner-sccache action.
ARG SCCACHE_VERSION=v0.20.1
ARG SCCACHE_SHA256=c9f6c5a3ae84d9da0956b28c357a365827bda33f3383647fc0b67484c74a5ea9
RUN curl -fsSL -o /tmp/sccache.tar.gz \
      "https://github.com/mozilla/sccache/releases/download/${SCCACHE_VERSION}/sccache-${SCCACHE_VERSION}-x86_64-unknown-linux-musl.tar.gz" \
    && echo "${SCCACHE_SHA256}  /tmp/sccache.tar.gz" | sha256sum --check --status \
    && tar -xzf /tmp/sccache.tar.gz -C /tmp --strip-components=1 \
    && install -m 0755 /tmp/sccache /usr/local/bin/sccache \
    && rm -f /tmp/sccache.tar.gz /tmp/sccache

# Node 22 (the version ci.yml's setup-node selects) with corepack, and the pnpm
# release desktop/package.json's packageManager field pins.
ARG NODE_VERSION=22.23.5
ARG PNPM_VERSION=11.1.1
RUN curl -fsSL -o /tmp/node.tar.gz \
      "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.gz" \
    && tar -xzf /tmp/node.tar.gz -C /usr/local --strip-components=1 \
    && rm -f /tmp/node.tar.gz \
    && corepack enable \
    && corepack prepare "pnpm@${PNPM_VERSION}" --activate

# Rust: rustup for the runner user with the pinned toolchain, its rustfmt and
# clippy components, and the wasm and Windows targets ci.yml installs per run.
USER runner
ARG RUST_TOOLCHAIN=1.99.1
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \
      | sh -s -- -y --default-toolchain none --profile minimal \
    && . "$HOME/.cargo/env" \
    && rustup toolchain install "${RUST_TOOLCHAIN}" --profile minimal \
       --component rustfmt --component clippy \
       --target wasm32-unknown-unknown --target x86_64-pc-windows-msvc \
    && rustup default "${RUST_TOOLCHAIN}"
ENV PATH="/home/runner/.cargo/bin:${PATH}"

#!/bin/sh
# ./build.sh [standard] [cache16]: compile with the local toolchain
cd "$(dirname "$0")/s9_bridge" || exit 1
root="$(cd ../../../.. && pwd)"
PATH="$(ls -d "$root"/.toolchain/gcc-arm-*/*/bin | head -1):$PATH"; export PATH
exec "${PYTHON:-python}" -X utf8 -B arm.py ${@:-standard cache16}

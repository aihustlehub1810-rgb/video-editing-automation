# Building the Windows installer

This repository contains the installer and app source. Use Go 1.24.4 and github.com/akavel/rsrc v0.10.2. From this directory run the following in a POSIX shell.

    go install github.com/akavel/rsrc@v0.10.2
    "$(go env GOPATH)/bin/rsrc" -arch amd64 -manifest local.manifest -o resource_windows_amd64.syso
    GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -buildvcs=false -trimpath -ldflags="-s -w" -o Reel-Voice-Setup.exe .

To run the regression tests, create a standard Python 3.14.2 environment. In app/ install linux.lock on Linux x64 or windows.lock on Windows x64. Run python -m unittest -v test_setup test_local test_instagram test_automation test_prompts test_master test_release test_native test_companions.

The installation workflow requires Windows. Cross-compilation and tests ran on Linux. Tests use simulated hardware and download data, local API endpoints and temporary project storage. They do not constitute an end-to-end Windows installation. The release is unsigned. See app/README.md for usage, model choices, storage and license references. Source is available under app/LICENSE.txt. External binaries and model weights are downloaded separately.

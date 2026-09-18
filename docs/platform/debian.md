# Debian OS

This platform uses Debian 12.11 "Bookworm". Debian 12 has since been removed the ISO from all download mirrors, but it can still be found.

Debian 12 creates a default Swap partition of 1 GB, but this is too small for the project.

During OS installation, the Swap partition size will be increased.

The rule we're going to use is 1 GB per 4 GB of memory. For example, if the VM uses 16 GB of memory, then the Swap size will be 4 GB.

Ideally, the Swap space should not be used unless memory is maxed out and needs drive space to cover the lack of memory. Use of Swap can also occur if there are memory leaks.

## Installation

- Install from ISO.
- Enter `django` as the first user.
- Change the partitioning so that the SWAP partition is 1GB for every 4GB of memory. So for a 16 Core VM, 4 GB should be set for the SWAP partition.
- Disable `Debian Desktop Environment`.
- Disable `GNOME`.
- Enabled `SSH server`.
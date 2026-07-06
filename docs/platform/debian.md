# Debian OS

Debian 12 creates a default Swap partition of 1 GB. This is too small for this project.

During OS installation, the Swap partition size will be increased.

The rule is 1 GB per 4 GB of memory. For example, if the VM uses 16 GB of memory, then the Swap size will be 4 GB.

Ideally, the Swap space should not be used unless memory is maxed out and needs drive space to cover the lack of memory. Use of Swap may also occur if there are memory leaks.

## Partitioning

During setup, the following steps are required to change the size of the swap partition.

TBD
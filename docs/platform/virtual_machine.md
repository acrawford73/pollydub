# Virtual Machine

## Operating System

This platform uses Debian 12.11 "Bookworm". Debian 12 has since been removed the ISO from all download mirrors, but this developer has copies.

## Installation

- Install from ISO.
- Use `django` as the first user.
- Change the partitioning so that the SWAP partition is 1GB for every 4GB of memory. So for a 16 Core VM, 4 GB should be set for the SWAP partition.
- Do not install Desktop software, server only.
- Select SSH.
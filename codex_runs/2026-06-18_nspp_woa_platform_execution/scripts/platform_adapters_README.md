# Platform Adapters

The adapters in this directory treat `NS3_FACTORY_ROOT` as read-only. They may
scan files, copy templates into this repository's `results/` tree, and write
command logs/manifests in the RC-MAC repository. They must not create, modify,
or delete files inside `NS3_FACTORY_ROOT`.


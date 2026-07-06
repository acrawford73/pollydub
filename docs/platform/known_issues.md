# Known Issues

Some Pip packages integrated into this project have known vulnerabilities.

Because a few packages are dependent on specific versions, upgrading is not possible for those packages.

### HuggingFace transformers vulnerable to remote code execution #212

Patched: 5.3.0

### HuggingFace Transformers allows for arbitrary code execution in the `Trainer` class #82

Patched: 5.0.0rc3

### Natural Language Toolkit (NLTK): URL-Encoded Path Traversal in nltk.data.load() Allows Arbitrary Local File Read #193

Patched: None

### Stanza: Remote Code Execution via Unsafe Pickle Deserialization in Model Loaders #209

Patched: 1.12.2

### PyTorch is vulnerable to memory corruption through its unpack_sequence function #131

Patched: 2.9.1

### PyTorch is vulnerable to memory corruption through its torch.lstm_cell function #133

Patched: 2.10.0

### PyTorch is vulnerable to memory corruption through its torch.jit.script function #132

Patched: None
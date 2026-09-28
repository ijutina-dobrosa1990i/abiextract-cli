# abiextract-cli

A Solidity ABI is the only stable map of a contract's surface, but calldata and
logs carry the hashed form: 4-byte selectors for functions, 32-byte topics for
events. This tool converts one direction offline, with no node and no network.

## Behaviour

- Reads either a bare ABI array or a build artifact that wraps it under `abi`.
- Canonicalises tuple inputs, so `tuple[]` becomes `(uint256,address)[]`.
- Emits `0x`-prefixed selectors for functions and full topics for events.
- Skips entries it cannot name instead of aborting the whole file.

Edge cases worth knowing:

- Keccak-256 is implemented in-tree; `hashlib.sha3_256` pads differently and
  would give wrong selectors.
- Duplicate signatures collapse, overloads stay distinct because their
  canonical signatures differ.
- Unreadable or malformed JSON exits 1 with the file name on stderr.

## Usage

    abiextract token.abi.json --selectors
    0xa9059cbb  transfer(address,uint256)
    0x70a08231  balanceOf(address)

    abiextract token.abi.json --events --json --sort

Exit codes: `0` rows printed, `1` read or parse failure.

## Caveats

- Only `function` and `event` entries are reported; errors and constructors are
  ignored on purpose.
- It is a cheap pre-commit guard: run it against a changed ABI and diff the
  output to see which selectors moved.

## Tests

    python -m unittest discover -s tests -v

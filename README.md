# phinity_verilog_axi_multiplier

Verilog project with cocotb tests for the **axi_stream_multiplier** module.

## Structure

```
phinity_verilog_axi_multiplier/
├── sources/
│   └── axi_stream_multiplier.sv  # 8-bit AXI Stream multiplier
├── tests/
│   └── test_axi_stream_multiplier_hidden.py
├── pyproject.toml
└── README.md
```

## Running tests

Requires Python 3.12+ and Icarus Verilog (`iverilog`). Use `uv run` or activate the project venv.

**All tests:**
```bash
uv run pytest tests/ -v
```

**AXI stream multiplier only:**
```bash
uv run pytest tests/test_axi_stream_multiplier_hidden.py -v
```

**Back-to-back handshake test only:**
```bash
uv run pytest tests/test_axi_stream_multiplier_hidden.py -v -k "back_to_back"
```

Optional: set `SIM=icarus` (default) or another simulator; `TESTCASE=<cocotb_test_name>` to run a single cocotb test.

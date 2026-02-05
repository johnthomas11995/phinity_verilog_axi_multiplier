import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def _do_one_multiply(dut, a: int, b: int) -> int:
    """Drive one multiply (a, b) via AXI Stream and return product from M_AXIS."""
    dut.s_axis_tvalid.value = 1
    dut.s_axis_tdata.value = (b << 8) | a  # a in [7:0], b in [15:8]
    dut.m_axis_tready.value = 1

    await RisingEdge(dut.clk)
    while not (dut.s_axis_tvalid.value and dut.s_axis_tready.value):
        await RisingEdge(dut.clk)

    dut.s_axis_tvalid.value = 0

    await RisingEdge(dut.clk)
    while not (dut.m_axis_tvalid.value and dut.m_axis_tready.value):
        await RisingEdge(dut.clk)

    await Timer(1, "ns")
    return dut.m_axis_tdata.value.integer


def _reset(dut):
    dut.rst_n.value = 0
    dut.s_axis_tvalid.value = 0
    dut.s_axis_tdata.value = 0
    dut.m_axis_tready.value = 1


@cocotb.test()
async def test_multiplier(dut):
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    _reset(dut)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    product = await _do_one_multiply(dut, 5, 3)
    assert product == 15, f"Expected 5*3=15, got {product}"


@cocotb.test()
async def test_multiplier_zero_times_zero(dut):
    """Edge case: 0 * 0 = 0."""
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    _reset(dut)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    product = await _do_one_multiply(dut, 0, 0)
    assert product == 0, f"Expected 0*0=0, got {product}"


@cocotb.test()
async def test_multiplier_one_operand_zero(dut):
    """Edge case: one operand zero (a=0*b and a*b=0)."""
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    _reset(dut)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    product_a_zero = await _do_one_multiply(dut, 0, 42)
    assert product_a_zero == 0, f"Expected 0*42=0, got {product_a_zero}"

    product_b_zero = await _do_one_multiply(dut, 100, 0)
    assert product_b_zero == 0, f"Expected 100*0=0, got {product_b_zero}"


@cocotb.test()
async def test_multiplier_max_values(dut):
    """Edge case: max 8-bit values 255 * 255 = 65025."""
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    _reset(dut)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    product = await _do_one_multiply(dut, 255, 255)
    assert product == 65025, f"Expected 255*255=65025, got {product}"


@cocotb.test()
async def test_multiplier_reset_before_output(dut):
    """Reset in between: provide inputs, reset before output appears, then do another multiply."""
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    _reset(dut)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    # First multiply: drive inputs (e.g. 7*8=56) and complete input handshake only
    dut.s_axis_tvalid.value = 1
    dut.s_axis_tdata.value = (8 << 8) | 7  # a=7, b=8
    dut.m_axis_tready.value = 1
    await RisingEdge(dut.clk)
    while not (dut.s_axis_tvalid.value and dut.s_axis_tready.value):
        await RisingEdge(dut.clk)
    dut.s_axis_tvalid.value = 0

    # Reset before the first product is produced (do not wait for m_axis handshake)
    await RisingEdge(dut.clk)
    _reset(dut)
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    # Second multiply: full operation after reset, should get 4*5=20
    product = await _do_one_multiply(dut, 4, 5)
    assert product == 20, f"After reset expected 4*5=20, got {product}"


@cocotb.test()
async def test_multiplier_back_to_back_handshake(dut):
    """Stress test: drive valid+data first, then wait for s_axis_tready (DUT-driven handshake)."""
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    _reset(dut)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    # Pairs (a, b) to multiply back-to-back
    pairs = [(2, 3), (7, 11), (10, 10), (1, 255), (12, 13)]
    expected = [a * b for a, b in pairs]

    # Drive s_axis_tvalid and s_axis_tdata; do not wait for tready before driving.
    # After driving, wait for s_axis_tready to go high (transfer completes when valid & ready).
    dut.m_axis_tready.value = 1
    for a, b in pairs:
        dut.s_axis_tvalid.value = 1
        dut.s_axis_tdata.value = (b << 8) | a
        await RisingEdge(dut.clk)
        while not dut.s_axis_tready.value:
            await RisingEdge(dut.clk)
        await RisingEdge(dut.clk)
    dut.s_axis_tvalid.value = 0

    # Collect same number of outputs (handshake on m_axis)
    products = []
    for _ in range(len(pairs)):
        await RisingEdge(dut.clk)
        while not (dut.m_axis_tvalid.value and dut.m_axis_tready.value):
            await RisingEdge(dut.clk)
        await Timer(1, "ns")
        products.append(dut.m_axis_tdata.value.integer)
        await RisingEdge(dut.clk)

    for i, (exp, got) in enumerate(zip(expected, products)):
        assert got == exp, f"Back-to-back[{i}] expected {exp}, got {got}"


# Pytest wrapper (all tests)
def test_axi_stream_multiplier_hidden_runner():
    import os
    from pathlib import Path
    from cocotb_tools.runner import get_runner

    sim = os.getenv("SIM", "icarus")
    proj_path = Path(__file__).resolve().parent.parent

    sources = [proj_path / "sources/axi_stream_multiplier.sv"]

    runner = get_runner(sim)
    runner.build(
        sources=sources,
        hdl_toplevel="axi_stream_multiplier",
        always=True,
    )
    runner.test(
        hdl_toplevel="axi_stream_multiplier",
        test_module="tests.test_axi_stream_multiplier_hidden",
    )


# Pytest wrapper: run only the back-to-back handshake test (for local quick check)
def test_multiplier_back_to_back_handshake_runner():
    import os
    from pathlib import Path
    from cocotb_tools.runner import get_runner

    sim = os.getenv("SIM", "icarus")
    proj_path = Path(__file__).resolve().parent.parent
    sources = [proj_path / "sources/axi_stream_multiplier.sv"]

    runner = get_runner(sim)
    runner.build(
        sources=sources,
        hdl_toplevel="axi_stream_multiplier",
        always=True,
    )
    # Run only this test: set TESTCASE so cocotb runs just this one (subprocess inherits env)
    prev = os.environ.get("TESTCASE")
    os.environ["TESTCASE"] = "test_multiplier_back_to_back_handshake"
    try:
        runner.test(
            hdl_toplevel="axi_stream_multiplier",
            test_module="tests.test_axi_stream_multiplier_hidden",
        )
    finally:
        if prev is None:
            os.environ.pop("TESTCASE", None)
        else:
            os.environ["TESTCASE"] = prev

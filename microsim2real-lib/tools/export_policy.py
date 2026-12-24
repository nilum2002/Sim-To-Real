from pathlib import Path
import re
import numpy as np
from stable_baselines3 import PPO


def _array_to_c(name: str, array: np.ndarray, dtype: str = "float") -> str:
    flat = array.flatten()
    values = ", ".join(f"{x:.8f}f" for x in flat)
    return f"const {dtype} {name}[{len(flat)}] = {{ {values} }};\n"


def generate_header(network: dict, output_path: str, header_guard: str = "POLICY_NETWORK_H"):
    layers = network["layers"]
    input_size = network["input_size"]
    output_size = network["output_size"]
    activation = network.get("activation", "tanh")

    lines = []
    lines.append(f"#ifndef {header_guard}")
    lines.append(f"#define {header_guard}")
    lines.append("")
    lines.append("#include <stdint.h>")
    lines.append("#include <math.h>")
    lines.append("")
    lines.append(f"#define POLICY_INPUT_SIZE  {input_size}")
    lines.append(f"#define POLICY_OUTPUT_SIZE {output_size}")
    lines.append("")

    # Write weights and biases
    for i, layer in enumerate(layers):
        w = layer["weight"]
        b = layer["bias"]
        lines.append(_array_to_c(f"policy_w{i}", w))
        if b is not None:
            lines.append(_array_to_c(f"policy_b{i}", b))
        lines.append("")

    # Activation helper
    if activation == "tanh":
        lines.append("static inline float act(float x) { return tanhf(x); }")
    else:
        lines.append("static inline float act(float x) { return x > 0.0f ? x : 0.0f; } // ReLU")
    lines.append("")

    # Find maximum layer size for a safe temporary buffer
    max_size = max(input_size, output_size)
    for layer in layers:
        max_size = max(max_size, layer["weight"].shape[0])

    lines.append("static inline void policy_forward(const float* input, float* output) {")
    lines.append(f"    float buf_a[{max_size}];")
    lines.append(f"    float buf_b[{max_size}];")
    lines.append("    float* curr = buf_a;")
    lines.append("    float* next = buf_b;")
    lines.append("")
    lines.append("    // Copy input")
    lines.append(f"    for (int i = 0; i < {input_size}; i++) curr[i] = input[i];")
    lines.append("")

    for i, layer in enumerate(layers):
        w = layer["weight"]
        out_size = w.shape[0]
        in_size = w.shape[1]
        is_last = i == len(layers) - 1

        lines.append(f"    // Layer {i}  ({in_size} -> {out_size})")
        lines.append(f"    for (int o = 0; o < {out_size}; o++) {{")
        lines.append(f"        float s = policy_b{i}[o];")
        lines.append(f"        for (int j = 0; j < {in_size}; j++) {{")
        lines.append(f"            s += policy_w{i}[o * {in_size} + j] * curr[j];")
        lines.append("        }")
        if is_last:
            lines.append("        next[o] = s;  // linear output")
        else:
            lines.append("        next[o] = act(s);")
        lines.append("    }")
        lines.append("")
        lines.append("    // swap buffers")
        lines.append("    { float* tmp = curr; curr = next; next = tmp; }")
        lines.append("")

    lines.append(f"    for (int i = 0; i < {output_size}; i++) output[i] = curr[i];")
    lines.append("}")
    lines.append("")
    lines.append(f"#endif // {header_guard}")

    Path(output_path).write_text("\n".join(lines))
    print(f"Generated: {output_path}")


def generate_python_network(network: dict, output_path: str):
    layers = network["layers"]
    input_size = network["input_size"]
    output_size = network["output_size"]
    activation = network.get("activation", "tanh")

    lines = []
    lines.append("#Auto-generated SimToReal policy network in Python")
    lines.append(f"POLICY_INPUT_SIZE  = {input_size}")
    lines.append(f"POLICY_OUTPUT_SIZE = {output_size}")
    lines.append("")

    for i, layer in enumerate(layers):
        w = layer["weight"]
        b = layer["bias"]

        w_rows = []
        for row in w:
            w_rows.append("[" + ", ".join(f"{x:.8f}" for x in row) + "]")
        lines.append(f"policy_w{i}=[" + ",\n    ".join(w_rows) + "]")
        lines.append("")

        if b is not None:
            b_str = ", ".join(f"{x:.8f}" for x in b)
            lines.append(f"policy_b{i}=[{b_str}]")
        else:
            lines.append(f"policy_b{i}=[0.0] * {w.shape[0]}  # No bias for this layer")
        lines.append("")

    lines.append("import math")
    if activation == "tanh":
        lines.append("def act(x) :")
        lines.append("    return math.tanh(x)")
    else:
        lines.append("def act(x) :")
        lines.append("    return x if x > 0.0 else 0.0")
    lines.append("")

    lines.append("def policy_forward(obs):")
    lines.append("    x=list(obs)")
    lines.append("")

    for i, layer in enumerate(layers):
        w = layer["weight"]
        out_size = w.shape[0]
        in_size = w.shape[1]
        is_last = i == len(layers) - 1

        lines.append(f"    # Layer {i} : ({in_size} -> {out_size})")
        lines.append(f"    next=[0.0]*{out_size}")
        lines.append(f"    for o in range({out_size}):")
        lines.append(f"        s=policy_b{i}[o]")
        lines.append(f"        for j in range({in_size}):")
        lines.append(f"            s += policy_w{i}[o][j] * x[j]")
        if is_last:
            lines.append("        next[o] = s  # linear output")
        else:
            lines.append("        next[o] = act(s)")
        lines.append("    x=next")
        lines.append("")

    lines.append("    return x")
    lines.append("")

    Path(output_path).write_text("\n".join(lines))
    print(f"Generated: {output_path}")


def generate_mpy_network(network: dict, output_path: str, micropython_version: str = None):
    """Generate the MicroPython module and precompile it to .mpy bytecode with mpy-cross.

    The board then only loads bytecode; compiling a large .py on the microcontroller itself
    can run out of RAM. micropython_version (e.g. "1.22") targets older firmware; by default the
    newest version supported by the installed mpy-cross is used.
    """
    import contextlib
    import io
    import subprocess
    import tempfile

    try:
        import mpy_cross
    except ImportError as e:
        raise RuntimeError("Building .mpy files needs mpy-cross: pip install mpy-cross") from e
    if micropython_version:
        mpy_cross.set_version(micropython_version, None)

    output_path = Path(output_path)
    with tempfile.TemporaryDirectory() as tmp:
        py_path = Path(tmp) / (output_path.stem + ".py")
        with contextlib.redirect_stdout(io.StringIO()):  # the temporary .py is not an output
            generate_python_network(network, str(py_path))
        proc = mpy_cross.run(
            "-s", py_path.name, "-o", str(output_path), str(py_path),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        _, err = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"mpy-cross failed:\n{err.decode(errors='replace')}")
    version = mpy_cross.run("--version", stdout=subprocess.PIPE).communicate()[0].decode().strip()
    print(f"Generated: {output_path}  ({version})")


def _layer_order_index(key: str) -> int:
    if "policy_net" in key:
        match = re.search(r"policy_net\.(\d+)", key)
        if match:
            return int(match.group(1))
    if "action_net" in key:
        return 10**6
    numbers = re.findall(r"\d+", key)
    return int(numbers[-1]) if numbers else 10**9


def load_sb3_policy(model_path: str) -> dict:
    model = PPO.load(model_path, device="cpu")
    state_dict = model.policy.state_dict()
    layers_by_index = {}

    for key, value in state_dict.items():
        if ("policy_net" not in key) and ("action_net" not in key):
            continue
        if key.endswith(".weight") or key.endswith(".bias"):
            index = _layer_order_index(key)
            entry = layers_by_index.setdefault(index, {"weight": None, "bias": None})
            arr = value.detach().cpu().numpy()
            if key.endswith(".weight"):
                entry["weight"] = arr
            else:
                entry["bias"] = arr

    layers = [layers_by_index[idx] for idx in sorted(layers_by_index.keys()) if layers_by_index[idx]["weight"] is not None]
    if not layers:
        raise RuntimeError("No policy_net/action_net layers were found.")

    act_name = type(model.policy.activation_fn).__name__.lower()
    activation = "relu" if "relu" in act_name else "tanh"
    return {
        "layers": layers,
        "input_size": layers[0]["weight"].shape[1],
        "output_size": layers[-1]["weight"].shape[0],
        "activation": activation,
    }


if __name__ == "__main__":
    import argparse

    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Export SB3 PPO policy to C header, Python, and .mpy.")
    parser.add_argument("model_path", nargs="?", default=str(script_dir / "esp32c3_policy_optimization.zip"))
    parser.add_argument("--format", choices=("c", "py", "mpy", "all"), default="all")
    parser.add_argument("--out-dir", default=str(script_dir))
    parser.add_argument("--mpy-version", default=None)
    args = parser.parse_args()

    network = load_sb3_policy(args.model_path)
    out_dir = Path(args.out_dir)

    if args.format in ("c", "all"):
        generate_header(network, str(out_dir / "policy_network.h"))
    if args.format in ("py", "all"):
        generate_python_network(network, str(out_dir / "policy_network.py"))
    if args.format in ("mpy", "all"):
        generate_mpy_network(network, str(out_dir / "policy_network.mpy"), micropython_version=args.mpy_version)

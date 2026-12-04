"""Polysilicon Benchmark Runner: C99 Horner vs Complex Eigensolver + 1,024-Point ZCC WASM32 Differential Corpus."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OMEGA_WASM_C = os.path.join(os.path.dirname(ROOT), "ZKAEDI_APEIRON_OMEGA", "kernels", "zkaedi_wasm_kernel.c")
WASM_OUT = os.path.join(ROOT, "kernels", "zkaedi_wasm_v3.wasm")
C_HARNESS = os.path.join(ROOT, "kernels", "wasm_c99_ref_1024.c")
C_BIN = os.path.join(ROOT, "kernels", "wasm_c99_ref_1024")
HORNER_C = os.path.join(ROOT, "kernels", "horner_benchmark.c")
HORNER_BIN = os.path.join(ROOT, "kernels", "horner_benchmark")


def main():
    # 1. Compile and run Horner benchmark
    subprocess.run(["gcc", "-O3", "-std=c99", "-Wall", "-Wextra", "-o", HORNER_BIN, HORNER_C, "-lm"], check=True)
    horner_out = json.loads(subprocess.check_output([HORNER_BIN], text=True))

    # 2. Run 1,024-point differential corpus between ZCC WASM32 in Node & GCC C99 fixed-point reference
    cases = []
    for i in range(1024):
        qw = -1536 + (i % 32) * 99
        qx = -1536 + (i // 32) * 99
        qy = 154 if (i % 6 != 0) else 0
        qz = -102 if (i % 9 != 0) else 0
        is_nc = (i % 13 == 0)
        pw, px, py, pz = (0, 0, 0, 0) if is_nc else (qw, qx, qy, qz)
        cw, cx, cy, cz = (-205, 717, 0, 0) if is_nc else (-205, 717, 154, -102)
        lam_q10 = [0, 128, 256, 424, 512, 1024, 1536, 2048][i % 8]
        cases.append((qw, qx, qy, qz, pw, px, py, pz, cw, cx, cy, cz, lam_q10, 128, 10947133))

    with open(OMEGA_WASM_C, "r", encoding="utf-8") as f:
        c_src = f.read()
    body = c_src[: c_src.index("int main(void)")]
    harness = (
        "#include <stdio.h>\n"
        + body
        + """
int main(void) {
    int qw,qx,qy,qz,pw,px,py,pz,cw,cx,cy,cz,lam,mi,rsq;
    while (scanf("%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
                 &qw,&qx,&qy,&qz,&pw,&px,&py,&pz,&cw,&cx,&cy,&cz,&lam,&mi,&rsq) == 15) {
        printf("%d\\n", zkaedi_step_q10(qw,qx,qy,qz,pw,px,py,pz,cw,cx,cy,cz,lam,mi,rsq));
    }
    return 0;
}
"""
    )
    with open(C_HARNESS, "w", encoding="utf-8") as f:
        f.write(harness)

    subprocess.run(["gcc", "-O3", "-std=c99", "-Wall", "-Wextra", "-o", C_BIN, C_HARNESS], check=True)
    stdin_txt = "\n".join(" ".join(str(v) for v in row) for row in cases) + "\n"
    c_vals = [int(x) for x in subprocess.check_output([C_BIN], input=stdin_txt, text=True).strip().splitlines()]

    node_script = (
        f"const fs=require('fs');\n"
        f"const buf=fs.readFileSync({json.dumps(WASM_OUT)});\n"
        f"const cases={json.dumps(cases)};\n"
        f"WebAssembly.instantiate(buf,{{}}).then(({{instance}})=>{{const fn=instance.exports.zkaedi_step_q10;\n"
        f"console.log(JSON.stringify(cases.map(a=>fn(...a))));}});"
    )
    w_vals = json.loads(subprocess.check_output(["/home/ZKAEDI/.local/bin/node", "-e", node_script], text=True))

    mismatches = sum(1 for a, b in zip(c_vals, w_vals) if a != b)
    report = {
        "campaign": "POLYSILICON_HORNER_AND_WASM_1024",
        "horner_vs_complex_eigensolver": horner_out,
        "wasm_1024pt_corpus": {
            "corpus_size": len(cases),
            "wasm_bytes": os.path.getsize(WASM_OUT),
            "mismatches_vs_gcc_c99": mismatches,
            "bounded_q10": sum(1 for v in w_vals if v < 0),
            "escaped_q10": sum(1 for v in w_vals if v >= 0),
        },
    }
    out_path = os.path.join(ROOT, "verification", "polysilicon_report.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    if mismatches != 0 or horner_out["classification_agreements"] != 100000:
        sys.exit(1)


if __name__ == "__main__":
    main()

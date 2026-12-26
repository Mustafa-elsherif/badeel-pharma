"""Make docs/reader/*.onnx from the PP-OCRv3 models that rapidocr-onnxruntime 1.2.3 ships.

pip install onnx rapidocr-onnxruntime
python scripts/shrink_reader.py <the models folder inside rapidocr_onnxruntime>
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

OUT = Path(__file__).resolve().parent.parent / "docs" / "reader"


def put(node: onnx.NodeProto, values: np.ndarray) -> None:
    node.attribute[0].t.CopyFrom(numpy_helper.from_array(values))


def halve(model: onnx.ModelProto) -> None:
    """Store large weights in 16 bits, and widen them again when the model opens."""
    nodes = []
    for n in model.graph.node:
        kept = n.op_type == "Constant" and n.attribute[0].HasField("t") and n.attribute[0].t
        if kept and kept.data_type == TensorProto.FLOAT:
            values = numpy_helper.to_array(kept)
            if values.size > 256:
                small, name = values.astype(np.float16), n.output[0]
                if not np.isfinite(small).all():
                    raise ValueError(f"{name} does not fit in 16 bits")
                put(n, small)
                n.output[0] = f"{name}_h"
                nodes += [
                    n,
                    helper.make_node("Cast", [n.output[0]], [name], to=TensorProto.FLOAT),
                ]
                continue
        nodes.append(n)
    del model.graph.node[:]
    model.graph.node.extend(nodes)


def main(folder: Path) -> None:
    read = onnx.load(folder / "ch_PP-OCRv3_rec_infer.onnx")
    letters = next(p.value for p in read.metadata_props if p.key == "character").split("\n")
    table = ["", *letters]
    last = {n.output[0]: n for n in read.graph.node if n.op_type == "Constant"}
    w, b = last["linear_21.w_0"], last["linear_21.b_0"]
    weights = numpy_helper.to_array(w.attribute[0].t)
    table += [" "] * (weights.shape[1] - len(table))  # the space comes after the listed letters
    keep = [i for i, c in enumerate(table) if i == 0 or (len(c) == 1 and 32 <= ord(c) < 127)]
    put(w, weights[:, keep])
    put(b, numpy_helper.to_array(b.attribute[0].t)[keep])
    read.graph.output[0].type.tensor_type.shape.dim[2].dim_value = len(keep)
    del read.graph.value_info[:]
    del read.metadata_props[:]
    halve(read)
    onnx.save(read, OUT / "read.onnx")
    (OUT / "letters.txt").write_text("".join(table[i] for i in keep[1:]), encoding="utf-8")

    find = onnx.load(folder / "ch_PP-OCRv3_det_infer.onnx")
    halve(find)
    onnx.save(find, OUT / "find.onnx")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

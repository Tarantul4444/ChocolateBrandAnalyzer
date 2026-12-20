"""Export the frozen classifier and optionally create a public static Space."""
import argparse
import sys
from pathlib import Path

import torch
from torch import nn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from predict import CLASSES, NORMALIZE, TEMPERATURE, load_model


class BrowserModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.model = load_model()
        norm = NORMALIZE.transforms[-1]
        self.register_buffer("mean", torch.tensor(norm.mean).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(norm.std).view(1, 3, 1, 1))

    def forward(self, image):
        logits = self.model((image - self.mean) / self.std)
        return torch.softmax(logits / TEMPERATURE, dim=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    model = BrowserModel().eval()
    sample = torch.rand(1, 3, 224, 224)
    path = HERE / "model.onnx"
    torch.onnx.export(model, sample, str(path), dynamo=False, opset_version=17,
                      input_names=["image"], output_names=["scores"])
    import onnxruntime as ort
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    scores = session.run(None, {"image": sample.numpy()})[0]
    torch.testing.assert_close(torch.from_numpy(scores), model(sample), atol=1e-5, rtol=1e-4)
    print("Verified ONNX output order:", CLASSES)
    if not args.publish:
        return
    from huggingface_hub import CommitOperationAdd, HfApi
    api = HfApi()
    repo = api.whoami()["name"] + "/chocolate-brand-analyzer"
    files = ["README.md", "index.html", "model.onnx"]
    operations = [CommitOperationAdd(path_in_repo=f, path_or_fileobj=str(HERE / f)) for f in files]
    print(api.create_repo(repo, repo_type="space", space_sdk="static", private=False))
    api.create_commit(repo_id=repo, repo_type="space", operations=operations,
                      commit_message="Publish browser classifier E4 seed 42")


if __name__ == "__main__":
    main()

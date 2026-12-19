"""Environment settings. Import before torch or transformers."""

import os


# Transformers can fetch compiled code ("kernels") from other repositories to run
# faster. Only the model weights are wanted here, so this is switched off.
os.environ["USE_HUB_KERNELS"] = "NO"
# Needed for repeatable results on the GPU.
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

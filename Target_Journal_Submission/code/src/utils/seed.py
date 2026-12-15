import os, random
import numpy as np

def set_seed(seed: int):
    """Seed python, numpy and (if present) torch. LightGBM/sklearn take explicit random_state arguments."""
    random.seed(seed); np.random.seed(seed); os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass

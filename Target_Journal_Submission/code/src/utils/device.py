"""Hardware detection: CUDA -> Apple-Silicon MPS -> CPU (no NVIDIA GPU is assumed)."""
def get_device():
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
        if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"

def describe_hardware():
    import platform, os
    info = {"device": get_device(), "cpu_count": os.cpu_count(), "platform": platform.platform(), "python": platform.python_version()}
    try:
        import torch
        info["torch"] = torch.__version__
        if info["device"] == "cuda":
            info["gpu"] = torch.cuda.get_device_name(0)
    except Exception:
        pass
    return info

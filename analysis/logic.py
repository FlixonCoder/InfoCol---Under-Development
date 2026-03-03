def evaluate_founders(f1_type, f2_type):
    f1 = f1_type.strip().lower()
    f2 = f2_type.strip().lower()

    if f1 == "non-tech" and f2 == "non-tech":
        return 2
    elif f1 != f2:
        return 1
    elif f1 == "tech" and f2 == "tech":
        return 0
    else:
        return -1  # fallback safety

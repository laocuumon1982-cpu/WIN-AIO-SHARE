# Lần đầu mở tool (hoặc khi bộ dữ liệu nhúng đổi): chép config.json + winaio.db nhúng sẵn vào thư mục Data cạnh file exe (file cũ giữ lại .truoc_khi_chep.bak).
def _winaio_seed():
    import os, sys, shutil, hashlib
    src = os.path.join(getattr(sys, "_MEIPASS", ""), "seed")
    names = ("config.json", "winaio.db")
    if not all(os.path.isfile(os.path.join(src, n)) for n in names):
        return
    data = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "Data")
    try:
        os.makedirs(data, exist_ok=True)
        h = hashlib.sha256()
        for n in names:
            with open(os.path.join(src, n), "rb") as f:
                h.update(f.read())
        mark = os.path.join(data, ".seed_" + h.hexdigest()[:12])
        if os.path.exists(mark):
            return
        for n in names:
            dst = os.path.join(data, n)
            if os.path.exists(dst):
                shutil.copy2(dst, dst + ".truoc_khi_chep.bak")
            for ext in ("-wal", "-shm", "-journal"):
                try:
                    os.remove(dst + ext)
                except OSError:
                    pass
            shutil.copyfile(os.path.join(src, n), dst)
        with open(mark, "w") as f:
            f.write("ok")
    except OSError:
        pass


_winaio_seed()
del _winaio_seed

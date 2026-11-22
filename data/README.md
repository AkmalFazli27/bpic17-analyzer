# Dataset BPIC17

Sumber: BPI Challenge 2017, 4TU.ResearchData:
https://data.4tu.nl/articles/dataset/BPI_Challenge_2017/12696884

Lokasi utama dataset pada workspace ini:

```text
datasets/BPI Challenge 2017.xes.gz
```

Folder `datasets/` diabaikan Git agar file besar tidak ikut ter-commit. Script
dan test juga mengenali lokasi alternatif berikut:

```text
data/BPI Challenge 2017.xes
data/BPI Challenge 2017.xes.gz
data/BPIC17.xes
```

Catat nama file, versi, dan tanggal unduh di bawah ini:

- Nama file: `BPI Challenge 2017.xes.gz`
- Versi/tanggal: BPI Challenge 2017 (4TU.ResearchData); tanggal unduh tidak dicatat
- Jumlah case/event (dari eksekusi terbaru): 31.509 case / 1.202.267 event

Catatan loader: `bpic17.core.loader.load_xes` saat ini menerima file `.xes`.
Dataset `.xes.gz` dibaca oleh script analisis melalui PM4Py, lalu dinormalisasi
ke kontrak DataFrame A1. File `.xes`, `.xes.gz`, dan arsip besar tidak boleh
di-commit. Folder `data/synthetic/` berisi log kecil untuk demo edge case dan
boleh di-commit.

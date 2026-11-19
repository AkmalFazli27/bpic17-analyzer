# Definisi Filter

Dokumen ini diisi oleh A1 dan seluruh anggota.

## Case

Satu instance proses dengan case ID yang sama.

## Cycle time

`max(time:timestamp) - min(time:timestamp)` per case, dalam hari.

## Urutan event

`(case:concept:name, time:timestamp, _order)`. `_order` menjamin urutan stabil saat timestamp sama.

## Contains

Case dipilih jika minimal satu event memiliki activity tertentu.

## Endpoint

Case dipilih jika event terakhir pada urutan trace memenuhi activity tertentu.

## Complete occurrence

Event dengan `lifecycle:transition == "complete"`.

## Same resource

Dua complete occurrence pada case yang sama memiliki `org:resource` identik dan tidak kosong.

## Eventually follows

Ada posisi `i < j` dengan activity pertama di `i` dan activity kedua di `j`.

## Persentase 11.22

`n_cases / denominator * 100`, dengan denominator seluruh case pada log aktif.

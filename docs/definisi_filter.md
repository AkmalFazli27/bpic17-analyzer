# Definisi Filter

Dokumen ini diisi oleh A1 dan seluruh anggota.

## Case

Satu instance proses dengan case ID yang sama.

## Cycle time

`max(time:timestamp) - min(time:timestamp)` per case, dalam hari.

## Urutan event

`(case:concept:name, time:timestamp, _order)`. `_order` menjamin urutan stabil saat timestamp sama.

## Contains

Case dipilih jika minimal satu event memiliki activity tertentu. Implementasi
`filter_contains(df, activity)`:

- membersihkan spasi di awal/akhir nama activity pada log dan parameter;
- mencocokkan nama activity secara tepat (peka huruf besar/kecil);
- mengembalikan Case ID unik sesuai urutan kemunculan pertama;
- tidak mengubah DataFrame masukan dan tidak membuang event dari trace.

## Endpoint

Case dipilih jika event terakhir pada urutan trace memenuhi activity tertentu.

## Complete occurrence

Event dengan `lifecycle:transition == "complete"`.

## Same resource

Dua complete occurrence pada case yang sama memiliki `org:resource` identik dan tidak kosong.

## Eventually follows

Ada posisi `i < j` dengan activity pertama di `i` dan activity kedua di `j`.
Untuk Exercise 11.22, activity pertama adalah `O_Cancelled` dan activity kedua
adalah `O_Accepted`. Event di antaranya diperbolehkan. Analisis berada pada
level case: satu case yang memiliki beberapa pasangan tetap dihitung satu kali,
dan tidak boleh disamakan dengan endpoint `O_Cancelled` pada Exercise 11.7 E.

## Persentase 11.22

`n_cases / denominator * 100`, dengan denominator seluruh case pada log aktif.

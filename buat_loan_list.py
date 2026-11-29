
import pandas as pd
import os
import gc
from pathlib import Path




def read_txt(file_path):

    df = pd.read_csv(
        file_path,
        sep=";",
        dtype=str,
        encoding="utf-8",
        low_memory=False
    )

    df.columns = (
        df.columns
        .str.strip()
        .str.replace("\ufeff", "", regex=False)
    )

    for col in df.columns:
        df[col] = (
            df[col]
            .astype("string")
            .str.strip()
        )

    return df



def format_date(series):

    s = (
        series
        .astype("string")
        .str.strip()
        .replace(["", "NULL", "null", "None", "nan"], pd.NA)
    )

    mask_yyyymmdd = s.str.fullmatch(r"\d{8}", na=False)

    result = pd.Series(
        pd.NaT,
        index=s.index,
        dtype="datetime64[ns]"
    )

    result.loc[mask_yyyymmdd] = pd.to_datetime(
        s.loc[mask_yyyymmdd],
        format="%Y%m%d",
        errors="coerce"
    )

    mask_other = ~mask_yyyymmdd

    result.loc[mask_other] = pd.to_datetime(
        s.loc[mask_other],
        errors="coerce",
        dayfirst=True
    )

    return result.dt.strftime("%Y-%m-%d").fillna("")




def run(file_antasena, file_llloan, file_slik, output_file,
        chunk_size=100_000):

    DELIMITER = ";"

    file_antasena = Path(file_antasena)
    file_llloan = Path(file_llloan)
    file_slik = Path(file_slik)
    output_file = Path(output_file)

    output_file.parent.mkdir(parents=True, exist_ok=True)

  
    print("Membaca LLOAN...")

    ll = read_txt(file_llloan)

    print(f"Jumlah LLOAN : {len(ll):,}")

    ll["FACILITY_NO"] = (
        ll["L0CSNO"].fillna("") + "-" +
        ll["L0FCTY"].fillna("") + "-" +
        ll["L0FISQ"].fillna("")
    )

    ll_selected = ll[
        [
            "L0LNNO",
            "FACILITY_NO",
            "L0LNTY",
            "L0DURA",
            "L0LPPI",
            "L0RPDT",
            "L0CIRT",
            "L0WOPI"
        ]
    ].copy()

    ll_selected = ll_selected.drop_duplicates(
        subset=["L0LNNO"],
        keep="first"
    )

    del ll
    gc.collect()



    print("\nMembaca SLIK...")

    slik = read_txt(file_slik)

    print(f"Jumlah SLIK : {len(slik):,}")

    slik_selected = slik[
        [
            "NO_REKENING",
            "JUMLAH_HARI_TUNGGAKAN",
            "TANGGAL_RESTRUKTURISASI_AWAL",
            "TANGGAL_RESTRUKTURISASI_AKHIR"
        ]
    ].copy()

    slik_selected = slik_selected.drop_duplicates(
        subset=["NO_REKENING"],
        keep="first"
    )

    del slik
 

    print("\nMulai membaca Antasena...")

    first_chunk = True
    total_rows = 0

    for chunk_no, antasena in enumerate(
        pd.read_csv(
            file_antasena,
            sep=DELIMITER,
            dtype=str,
            encoding="utf-8",
            low_memory=False,
            chunksize=chunk_size
        ),
        start=1
    ):

        print(
            f"Memproses chunk {chunk_no} "
            f"| {len(antasena):,} rows"
        )

        antasena.columns = (
            antasena.columns
            .str.strip()
            .str.replace("\ufeff", "", regex=False)
        )

        for col in antasena.columns:
            antasena[col] = (
                antasena[col]
                .astype("string")
                .str.strip()
            )

        # ACCOUNT STATUS

        baki_debet = pd.to_numeric(
            antasena["bakiDebet"]
            .astype("string")
            .str.replace(",", "", regex=False)
            .str.strip(),
            errors="coerce"
        ).fillna(0)

        antasena["ACCOUNT_STATUS"] = (
            baki_debet
            .eq(0)
            .map({
                True: "Close",
                False: "Aktif"
            })
        )

        # RESTRUCTURE FLAG

        antasena["RESTRUCTURE_FLAG"] = (
            antasena["sifatKreditPembiayaan"]
            .isin(["1", "5"])
            .map({
                True: "1",
                False: "0"
            })
        )

        # JOIN ANTASENA -> LLOAN

        hasil = antasena.merge(
            ll_selected,
            how="left",
            left_on="nomorRekening",
            right_on="L0LNNO"
        )

        # JOIN ANTASENA -> SLIK

        hasil = hasil.merge(
            slik_selected,
            how="left",
            left_on="nomorRekening",
            right_on="NO_REKENING"
        )

        # FINAL OUTPUT

        hasil_final = pd.DataFrame({

            "REPORTING_DATE":
                format_date(hasil["periodeData"]),

            "ACCOUNT_NO":
                hasil["nomorRekening"],

            "FACILITY_NO":
                hasil["FACILITY_NO"],

            "CUSTOMER_ID":
                hasil["idDebitur"],

            "ACCOUNT_STATUS":
                hasil["ACCOUNT_STATUS"],

            "PRODUCT_TYPE":
                hasil["L0LNTY"],

            "ORIGINAL_TENOR":
                hasil["L0DURA"],

            "START_DATE":
                format_date(hasil["tanggalMulai"]),

            "MATURITY_DATE":
                format_date(hasil["tanggalJatuhTempo"]),

            "PAID_OFF_DATE":
                format_date(hasil["L0LPPI"]),

            "WRITE_OFF_DATE":
                format_date(hasil["L0RPDT"]),

            "CONTRACTUAL_INTEREST_RATE":
                hasil["L0CIRT"],

            "EFFECTIVE_INTEREST_RATE":
                hasil["L0CIRT"],

            "COLLECTABILITY":
                hasil["kualitas"],

            "DAYS_PAST_DUE":
                hasil["JUMLAH_HARI_TUNGGAKAN"],

            "RESTRUCTURE_FLAG":
                hasil["RESTRUCTURE_FLAG"],

            "RESTRUCTURE_DATE":
                format_date(hasil["TANGGAL_RESTRUKTURISASI_AWAL"]),

            "RESTRUCTURE_REVIEW_DATE":
                format_date(hasil["TANGGAL_RESTRUKTURISASI_AKHIR"]),

            "SEGMENT":
                hasil["jenisPenggunaan"],

            "LIMIT_AMOUNT":
                hasil["plafon"],

            "UNDRAWN_AMOUNT":
                hasil["kelonggaranTarikCommitted"],

            "OUTSTANDING_BALANCE":
                hasil["jumlah"],

            "WRITE_OFF_BALANCE":
                hasil["L0WOPI"],

            "ACCRUED_INTEREST":
                hasil["sukuBungaPersentaseImbalanBulanLaporan"],

            "PAID_OFF_DATE2":
                format_date(hasil["L0RPDT"]),

            "CADANGAN_KERUGIAN_PENURUNAN_NILAI_ASET_BAIK":
                hasil["cadanganKerugianPenurunanNilaiAsetBaik"],

            "CADANGAN_KERUGIAN_PENURUNAN_NILAI_ASET_KURANG_BAIK":
                hasil["cadanganKerugianPenurunanNilaiAsetKurangBaik"],

            "CADANGAN_KERUGIAN_PENURUNAN_NILAI_ASET_TIDAK_BAIK":
                hasil["cadanganKerugianPenurunanNilaiAsetTidakBaik"]

        })

        # SAVE TXT

        hasil_final.to_csv(
            output_file,
            sep=DELIMITER,
            index=False,
            mode="w" if first_chunk else "a",
            header=first_chunk,
            encoding="utf-8"
        )

        total_rows += len(hasil_final)

        first_chunk = False

        del antasena
        del hasil
        del hasil_final

        gc.collect()


    print("PROSES SELESAI")

    print(f"Total output : {total_rows:,}")
    print(f"File output  : {output_file}")
  

    return output_file

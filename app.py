
import streamlit as st
import tempfile
from pathlib import Path

from processors.buat_loan_list import run




st.set_page_config(
    page_title="Loan List Generator",
    page_icon="📊",
    layout="wide"
)



st.title("Loan List Generator")
st.caption("Aplikasi pengolahan data Antasena, LLOAN, dan SLIK")

st.divider()



st.subheader("1. Upload File Input")

col1, col2, col3 = st.columns(3)

with col1:
    file_antasena = st.file_uploader(
        "File Antasena",
        type=["txt"],
        key="antasena"
    )

with col2:
    file_llloan = st.file_uploader(
        "File LLOAN",
        type=["txt"],
        key="llloan"
    )

with col3:
    file_slik = st.file_uploader(
        "File SLIK",
        type=["txt"],
        key="slik"
    )


st.divider()



st.subheader("2. Pengaturan")

chunk_size = st.number_input(
    "Chunk Size",
    min_value=10000,
    max_value=500000,
    value=100000,
    step=10000
)

st.divider()

if st.button("🚀 Proses Loan List", type="primary", use_container_width=True):

    if not file_antasena or not file_llloan or not file_slik:
        st.error("Silakan upload ketiga file terlebih dahulu.")

    else:
        try:
            with st.spinner("Sedang memproses Loan List. Mohon tunggu..."):

                with tempfile.TemporaryDirectory() as temp_dir:

                    temp_path = Path(temp_dir)

                    # Simpan file upload ke folder sementara
                    path_antasena = temp_path / "antasena.txt"
                    path_llloan = temp_path / "llloan.txt"
                    path_slik = temp_path / "slik.txt"

                    path_output = temp_path / "loan_list.txt"

                    path_antasena.write_bytes(file_antasena.getvalue())
                    path_llloan.write_bytes(file_llloan.getvalue())
                    path_slik.write_bytes(file_slik.getvalue())

                    # Panggil fungsi utama dari processor
                    run(
                        file_antasena=path_antasena,
                        file_llloan=path_llloan,
                        file_slik=path_slik,
                        output_file=path_output,
                        chunk_size=int(chunk_size)
                    )

                    # Periksa hasil proses
                    if not path_output.exists():
                        raise FileNotFoundError(
                            "File output Loan List tidak ditemukan."
                        )

                    # Baca hasil agar bisa diunduh
                    hasil_txt = path_output.read_bytes()

            st.success("Loan List berhasil dibuat!")

            st.download_button(
                label="⬇️ Download Loan List",
                data=hasil_txt,
                file_name="loan_list.txt",
                mime="text/plain",
                use_container_width=True
            )

        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
            st.exception(e)



st.divider()

st.caption("Loan List Generator | MIS Data Processing")

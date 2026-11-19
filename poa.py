# Daftar pihak yang memiliki kewenangan
AUTHORITIES = {
    "Universitas",
    "Kementerian",
    "Lembaga Verifikasi",
    "Akademik"
}


def proof_of_authority(authority):

    if authority in AUTHORITIES:
        return True

    return False
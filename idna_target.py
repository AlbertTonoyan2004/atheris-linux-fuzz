"""Non-networking IDNA library target."""

def check_idna(data: bytes):
    import idna
    try:
        idna.decode(data)
    except idna.IDNAError:
        pass

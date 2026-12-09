"""Aviso de pocas imágenes de fondo (ambrnoir, wyrescapes). Solo avisa: la rueda no se frena."""
LOW = 50


def low_text(name, count):
    """Texto del aviso, o ``None`` si hay suficientes imágenes."""
    if count >= LOW:
        return None
    return (f'{name}: pocas imágenes de fondo (hay {count}, lo ideal son {LOW} o más). '
            'Sumá más a Dropbox para que no se note la repetición.')

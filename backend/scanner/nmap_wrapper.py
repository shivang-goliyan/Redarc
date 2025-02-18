class ScanError(Exception):
    pass


class NmapNotFound(ScanError):
    pass


class ScanTimeout(ScanError):
    pass


class InvalidTarget(ScanError):
    pass

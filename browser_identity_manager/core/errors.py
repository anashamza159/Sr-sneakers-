"""Exceptions whose messages are safe to show directly to the user."""


class IdentityManagerError(Exception):
    """Base class for every expected application error."""


class ProfileNotFoundError(IdentityManagerError):
    pass


class ProfileExistsError(IdentityManagerError):
    pass


class ProfileCorruptedError(IdentityManagerError):
    pass


class ProfileLockedError(IdentityManagerError):
    pass


class ProfileValidationError(IdentityManagerError):
    def __init__(self, message, issues=()):
        super().__init__(message)
        self.issues = list(issues)


class BrowserError(IdentityManagerError):
    pass


class CdpError(BrowserError):
    pass

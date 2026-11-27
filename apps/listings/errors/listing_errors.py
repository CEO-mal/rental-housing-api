from apps.common.errors import NotFoundError, PermissionDeniedError


class ListingNotFoundError(NotFoundError):
    default_message = 'Listing not found.'
    code = 'listing_not_found'


class NotListingOwnerError(PermissionDeniedError):
    default_message = 'You can only manage your own listings.'
    code = 'not_listing_owner'

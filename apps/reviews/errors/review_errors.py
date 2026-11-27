from apps.common.errors import ConflictError, NotFoundError, PermissionDeniedError


class ReviewNotFoundError(NotFoundError):
    default_message = 'Review not found.'
    code = 'review_not_found'


class ReviewNotAllowedError(PermissionDeniedError):
    default_message = 'Only guests whose confirmed stay at this listing has ended can leave a review.'
    code = 'review_not_allowed'


class AlreadyReviewedError(ConflictError):
    default_message = 'You have already reviewed every stay at this listing.'
    code = 'already_reviewed'


class NotReviewAuthorError(PermissionDeniedError):
    default_message = 'You can only change your own reviews.'
    code = 'not_review_author'

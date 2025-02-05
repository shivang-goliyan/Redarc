from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    error_code = getattr(exc, 'default_code', 'error')

    if isinstance(response.data, dict):
        detail = response.data.get('detail')
        if detail:
            message = str(detail)
        else:
            parts = []
            for field, errors in response.data.items():
                if isinstance(errors, list):
                    for e in errors:
                        parts.append(f"{field}: {e}")
                else:
                    parts.append(f"{field}: {errors}")
            message = '; '.join(parts)
            error_code = 'validation_error'
    elif isinstance(response.data, list):
        message = '; '.join(str(e) for e in response.data)
    else:
        message = str(response.data)

    response.data = {
        'error': {
            'code': error_code,
            'message': message,
        }
    }
    return response

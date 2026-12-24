from unittest.mock import Mock
from google.genai import errors

from app.routes import retry_gemini_call


def test_retry_succeeds_after_temporary_errors():

    mock_api = Mock()

    mock_api.side_effect = [
        errors.APIError(503, {"error": {"message": "Service unavailable"}}),
        errors.APIError(503, {"error": {"message": "Service unavailable"}}),
        "Gemini response successful"
    ]

    result = retry_gemini_call(
        mock_api,
        max_retries=3
    )

    assert result == "Gemini response successful"
    assert mock_api.call_count == 3



def test_retry_does_not_retry_permanent_error():

    mock_api = Mock()

    mock_api.side_effect = errors.APIError(
        403,
        {"error": {"message": "Permission denied"}}
    )

    try:
        retry_gemini_call(mock_api, max_retries=3)
        assert False, "Expected APIError was not raised"

    except errors.APIError as e:
        assert e.code == 403

    assert mock_api.call_count == 1

def test_retry_stops_after_max_retries():

    mock_api = Mock()

    mock_api.side_effect = errors.APIError(
        503,
        {"error": {"message": "Service unavailable"}}
    )

    try:
        retry_gemini_call(mock_api, max_retries=3)
        assert False, "Expected APIError was not raised"

    except errors.APIError as e:
        assert e.code == 503

    assert mock_api.call_count == 4
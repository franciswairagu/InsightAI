import os
import requests
import mimetypes
import streamlit as st

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000/api/v1"
)

class APIError(Exception):
    pass


def _request(method, endpoint, **kwargs):
    url = f"{API_BASE_URL.rstrip('/')}{endpoint}"

    # Retrieve the backend jwT from the streamlit session
    access_token = st.session_state.get("access_token")

    if not access_token:
        raise APIError(
            "Your session has expired. Please sign in again."
        )

    # Attach authentication to every protected API request
    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"Bearer {access_token}"

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            timeout=300,
            **kwargs
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError as error:
        response = error.response

        if response is not None and response.status_code == 401:
            raise APIError(
                "Your session has expired. Please sign in again."
            ) from error

        status_code = response.status_code if response is not None else "Unknown"

        try:
            body = response.json()
            detail = body.get("detail", body)
        except (ValueError, AttributeError):
            detail = response.text[:500] if response is not None else str(error)

        raise APIError(
            f"Backend returned HTTP {status_code}: {detail}"
        ) from error

    except requests.exceptions.ConnectionError as error:
        raise APIError(
            "Cannot connect to Nexora's backend."
            "Check that the FastAPI server is running."
        ) from error

    except requests.exceptions.Timeout as error:
        raise APIError(
            "The request timed out. Please try again."
        ) from error


def upload_dataset(file):
    content_type = (
        mimetypes.guess_type(file.name)[0]
        or "application/octet-stream"
    )

    return _request(
        "POST",
        "/datasets/upload",
        files={
            "file": (
                file.name,
                file.getvalue(),
                content_type
            )
        },
    )


def list_datasets(limit=20, offset=0):
    return _request(
        "GET",
        "/datasets",
        params={
            "limit": limit,
            "offset": offset
        }
    )



def get_dataset(dataset_id):
    return _request(
        "GET",
        f"/datasets/{dataset_id}"
    )



def get_dataset_schema(dataset_id):
    return _request(
        "GET",
        f"/datasets/{dataset_id}/schema"
    )


def ask_question(dataset_id, question):
    return _request(
        "POST",
        f"/datasets/{dataset_id}/query",
        json={"question": question}
    )


def get_query_history(dataset_id, limit=20, offset=0):
    return _request(
        "GET",
        f"/datasets/{dataset_id}/queries",
        params={
            "limit": limit,
            "offset": offset
        }
    )


def get_query_details(query_id):
    return _request(
        "GET",
        f"/queries/{query_id}"
    )

def get_dataset_profile(dataset_id):
    return _request(
        "GET",
        f"/datasets/{dataset_id}/profile"
    )

def delete_dataset(dataset_id):
    return _request(
        "DELETE",
        f"/datasets/{dataset_id}"
    )


def get_admin_stats():
    return _request("GET", "/admin/stats")


def list_admin_users(limit=20, offset=0, search=None):
    params = {
        "limit": limit,
        "offset": offset,
    }

    if search and search.strip():
        params["search"] = search.strip()

    return _request(
        "GET",
        "/admin/users",
        params=params
    )


def update_admin_user_role(user_id, role):
    return _request(
        "PATCH",
        f"/admin/users/{user_id}/role",
        json={"role": role}
    )


def list_admin_datasets(limit=20, offset=0):
    return _request(
        "GET",
        "/admin/datasets",
        params={
            "limit": limit,
            "offset": offset
        },
    )
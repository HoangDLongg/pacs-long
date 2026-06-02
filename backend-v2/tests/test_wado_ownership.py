"""Unit tests for WADO ownership check in api/dicom.py (Task W2-04).

8 tests covering:
  - No token → 401
  - Invalid/expired token → 401
  - Refresh token rejected → 401
  - Doctor can view any instance
  - Patient own study → allowed
  - Patient other study → 403
  - Instance not found → 404
  - Patient not linked → 403
"""

import pytest
from unittest.mock import patch, MagicMock
from jose import jwt
from datetime import datetime, timedelta

TEST_SECRET = "a" * 64
TEST_ALGORITHM = "HS256"


def _make_token(role="doctor", user_id=1, linked_patient_id=None, expired=False):
    exp = datetime.utcnow() + timedelta(hours=-1 if expired else 1)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "exp": exp,
    }
    if linked_patient_id is not None:
        payload["linked_patient_id"] = linked_patient_id
    return jwt.encode(payload, TEST_SECRET, algorithm=TEST_ALGORITHM)


@pytest.fixture(autouse=True)
def mock_jwt_config(monkeypatch):
    """Patch JWT config for all WADO tests."""
    import config as _cfg
    monkeypatch.setattr(_cfg, "JWT_SECRET", TEST_SECRET)
    monkeypatch.setattr(_cfg, "JWT_ALGORITHM", TEST_ALGORITHM)
    monkeypatch.setattr(_cfg, "ORTHANC_URL", "http://mock:8042")


# ── No Token ──────────────────────────────────────────────────

class TestWadoNoToken:
    def test_no_token_returns_401(self):
        from api.dicom import get_wado
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="abc123", token=None, request=None)
        assert exc.value.status_code == 401


# ── Invalid Token ─────────────────────────────────────────────

class TestWadoInvalidToken:
    def test_expired_token(self):
        from api.dicom import get_wado
        from fastapi import HTTPException
        token = _make_token(expired=True)
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="abc123", token=token)
        assert exc.value.status_code == 401

    def test_garbage_token(self):
        from api.dicom import get_wado
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="abc123", token="not.valid")
        assert exc.value.status_code == 401

    def test_refresh_token_rejected(self):
        from api.dicom import get_wado
        from fastapi import HTTPException
        payload = {
            "sub": "1", "role": "doctor", "type": "refresh",
            "exp": datetime.utcnow() + timedelta(hours=1),
        }
        token = jwt.encode(payload, TEST_SECRET, algorithm=TEST_ALGORITHM)
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="abc123", token=token)
        assert exc.value.status_code == 401


# ── Doctor Access ─────────────────────────────────────────────

class TestWadoDoctorAccess:
    @patch("api.dicom.requests.get")
    def test_doctor_can_view_any_instance(self, mock_get):
        from api.dicom import get_wado
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"Content-Length": "1024"}
        mock_resp.iter_content = MagicMock(return_value=[b"dicom-data"])
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        token = _make_token(role="doctor")
        result = get_wado(objectId="inst-001", token=token)
        assert result is not None


# ── Patient Ownership ─────────────────────────────────────────

class TestWadoPatientOwnership:
    @patch("api.dicom.release_connection")
    @patch("api.dicom.get_connection")
    @patch("api.dicom.OrthancClient.get_instance")
    @patch("api.dicom.requests.get")
    def test_patient_own_study_allowed(self, mock_req, mock_orthanc, mock_conn, mock_rel):
        from api.dicom import get_wado
        mock_orthanc.return_value = {"ParentStudy": "orth-study-1"}
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"patient_id": 10}
        mock_conn.return_value.cursor.return_value = mock_cursor

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {}
        mock_resp.iter_content = MagicMock(return_value=[b"data"])
        mock_resp.raise_for_status = MagicMock()
        mock_req.return_value = mock_resp

        token = _make_token(role="patient", linked_patient_id=10)
        result = get_wado(objectId="inst-001", token=token)
        assert result is not None

    @patch("api.dicom.release_connection")
    @patch("api.dicom.get_connection")
    @patch("api.dicom.OrthancClient.get_instance")
    def test_patient_other_study_forbidden(self, mock_orthanc, mock_conn, mock_rel):
        from api.dicom import get_wado
        from fastapi import HTTPException
        mock_orthanc.return_value = {"ParentStudy": "orth-study-2"}
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"patient_id": 99}
        mock_conn.return_value.cursor.return_value = mock_cursor

        token = _make_token(role="patient", linked_patient_id=10)
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="inst-002", token=token)
        assert exc.value.status_code == 403

    @patch("api.dicom.OrthancClient.get_instance")
    def test_patient_instance_not_found(self, mock_orthanc):
        from api.dicom import get_wado
        from fastapi import HTTPException
        mock_orthanc.return_value = None
        token = _make_token(role="patient", linked_patient_id=10)
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="nonexistent", token=token)
        assert exc.value.status_code == 404

    def test_patient_not_linked(self):
        from api.dicom import get_wado
        from fastapi import HTTPException
        token = _make_token(role="patient", linked_patient_id=None)
        with pytest.raises(HTTPException) as exc:
            get_wado(objectId="inst-001", token=token)
        assert exc.value.status_code == 403

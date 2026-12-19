import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
import refresh_ouigo as updater


def fixture(end="20261212", exceptions=""):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, content in {
            "stops.txt": "stop_id,stop_name,stop_lat,stop_lon\na,Madrid,40,-3\n",
            "routes.txt": "route_id,route_short_name,route_type\nr,Ouigo,2\n",
            "trips.txt": "route_id,service_id,trip_id\nr,s,t\n",
            "stop_times.txt": "trip_id,stop_id,stop_sequence,arrival_time,departure_time\nt,a,1,12:00:00,12:00:00\n",
            "calendar.txt": ("service_id,start_date,end_date,monday,tuesday,wednesday,thursday,friday,saturday,sunday\n"
                             f"s,20260626,{end},1,1,1,1,1,1,1\n"),
            "calendar_dates.txt": "service_id,date,exception_type\n" + exceptions,
        }.items():
            archive.writestr(name, content)
    return output.getvalue()


class UpdaterChecks(unittest.TestCase):
    def test_only_real_service_counts(self):
        data = fixture("20261213", "s,20261213,2\nunused,20270101,1\n")
        self.assertEqual(updater.inspect_gtfs(data)[1], "20261212")
        self.assertEqual(updater.inspect_gtfs(fixture(exceptions="s,20261214,1\n"))[1], "20261214")
        files = {"calendar_dates.txt": "service_id,date,exception_type\ns,20270105,1\n"}
        self.assertEqual(updater.service_range(files, [{"service_id": "s"}]), ("20270105", "20270105"))

    def test_daily_run_waits_then_recovers_and_does_not_hide_failures(self):
        item = {"id": 1766, "fechaActualizacion": "2026-07-02", "esValido": True, "nombreTipoFichero": "GTFS"}
        dataset = {"id": 1515, "ficheros": [item]}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "step-output"
            previous = root / "ouigo.json"
            previous.write_text("unchanged")

            def run(data):
                with mock.patch.dict(os.environ, NAP_API_KEY="test", GITHUB_OUTPUT=str(output)), \
                     mock.patch.object(sys, "argv", ["refresh_ouigo.py", "--output", str(root)]), \
                     mock.patch.object(updater, "api", side_effect=[dataset, {"enlaceDescarga": "test"}]), \
                     mock.patch.object(updater, "fetch", return_value=data):
                    updater.main(now=dt.datetime(2026, 12, 13, tzinfo=dt.timezone.utc))

            run(fixture())
            self.assertEqual(previous.read_text(), "unchanged")
            self.assertFalse(output.exists())
            with self.assertRaises(zipfile.BadZipFile):
                run(b"not a zip")
            with self.assertRaises(ValueError):
                run(fixture("20261399"))
            self.assertEqual(previous.read_text(), "unchanged")
            self.assertFalse(output.exists())
            run(fixture("20270630"))
            self.assertEqual(output.read_text(), "publish=true\n")
            self.assertEqual(json.loads(previous.read_text())["validUntil"], "20270630")

    def test_select_latest_valid_static_feed(self):
        files = [
            {"id": 1, "esValido": True, "nombreTipoFichero": "GTFS", "fechaActualizacion": "2026-07-01"},
            {"id": 2, "esValido": False, "nombreTipoFichero": "GTFS", "fechaActualizacion": "2026-11-01"},
            {"id": 3, "esValido": True, "nombreTipoFichero": "GTFS-RT", "fechaActualizacion": "2026-11-01"},
            {"id": 4, "esValido": True, "nombreTipoFichero": "GTFS", "fechaActualizacion": "2026-10-01"},
        ]
        self.assertEqual(updater.select_file({"id": 1515, "ficheros": files})["id"], 4)

    def test_publication_matches_archive_and_keeps_last_success_on_failure(self):
        now = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = fixture()
            manifest = updater.publish(root, data, {"id": 1766, "fechaActualizacion": "2026-07-02T08:17:54Z"}, now)
            self.assertEqual(manifest["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual((root / manifest["archive"]).read_bytes(), data)
            self.assertFalse(manifest["realtime"])
            self.assertEqual(manifest["validUntil"], "20261212")
            original = (root / "ouigo.json").read_bytes()
            for invalid in [b"<html>Maintenance</html>", fixture("20261001")]:
                with self.assertRaises(Exception):
                    updater.publish(root, invalid, {"id": 8, "fechaActualizacion": "2026-11-01T00:00:00Z"}, now)
                self.assertEqual((root / "ouigo.json").read_bytes(), original)
            self.assertNotIn("enlaceDescarga", json.loads(original))

    def test_no_credentials_to_other_hosts(self):
        with self.assertRaises(ValueError):
            updater.fetch("https://example.org/file", key="private-key")

    def test_archive_traversal_is_rejected(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("../stops.txt", "invalid")
        with self.assertRaises(ValueError):
            updater.inspect_gtfs(data.getvalue())


if __name__ == "__main__":
    unittest.main()

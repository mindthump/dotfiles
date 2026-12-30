"""Tests for send2mac. Run with: python3 -m unittest discover tests

Two temporary home folders stand in for the two Macs. Stand-ins for ssh, scutil
and trash go first on PATH; rsync is the real one, 3.2.4 or later.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "dot_local/bin/executable_send2mac"

FAKE_SSH = """#!/bin/sh
# Runs the remote command here, as the other Mac
while [ $# -gt 0 ]; do
    case $1 in
        -G) exit 0 ;;
        -O) exit 0 ;;
        -MNf) if [ -e "$HOME/asleep" ]; then
                  rm "$HOME/asleep"; cat "$HOME/.error" >&2; exit 255
              fi
              [ -z "$FAKE_SSH_ERROR" ] || { echo "$FAKE_SSH_ERROR" >&2; exit 255; }; exit 0 ;;
        -o|-l) shift 2 ;;
        *) break ;;
    esac
done
shift
export HOME="$FAKE_REMOTE_HOME" FAKE_NAME="$FAKE_REMOTE_NAME"
cd "$HOME" && exec sh -c "$*"
"""
FAKE_SCUTIL = '#!/bin/sh\necho "$FAKE_NAME"\n'
FAKE_TRASH = '#!/bin/sh\nmkdir -p "$HOME/.Trash" && mv "$@" "$HOME/.Trash/"\n'


class Send2MacTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.here, self.there, self.bin = root / "here", root / "there", root / "bin"
        for folder in (self.here, self.there, self.bin):
            folder.mkdir()
        for name, text in (("ssh", FAKE_SSH), ("scutil", FAKE_SCUTIL), ("trash", FAKE_TRASH)):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)
        for name in ("cp2pro", "cp2air", "mv2pro", "mv2air"):
            (self.bin / name).symlink_to(SCRIPT)
        self.env = {**os.environ, "HOME": str(self.here), "FAKE_NAME": "MacBook-Air",
                    "FAKE_REMOTE_NAME": "MacBook-Pro", "FAKE_REMOTE_HOME": str(self.there),
                    "PATH": f"{self.bin}:{os.environ['PATH']}"}
        self.env.pop("SEND2MAC_HOST", None)

    def send(self, *args, code=0, **env):
        python = subprocess.run(["which", "python3"], capture_output=True, text=True).stdout.strip()
        command = [python, str(self.bin / args[0]), *map(str, args[1:])]
        result = subprocess.run(command, cwd=self.here, env={**self.env, **env},
                                stdin=subprocess.DEVNULL, capture_output=True, text=True)
        self.output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, self.output)
        return self.output

    def write(self, root, name, text="data"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def files(self, root):
        return {str(p.relative_to(root)): p.read_text() for p in root.rglob("*") if p.is_file()}

    # --- names and arguments

    def test_refuses_on_the_receiving_mac(self):
        self.write(self.here, "a")
        out = self.send("cp2pro", "a", "b", code=1, FAKE_NAME="MacBook-Pro")
        self.assertIn("use cp2air", out)
        out = self.send("mv2air", "a", "b", code=1)
        self.assertIn("use mv2pro", out)
        self.assertEqual(self.files(self.there), {})

    def test_refuses_when_the_host_is_this_mac(self):
        self.write(self.here, "a")
        self.send("cp2pro", "a", "b", code=1, FAKE_REMOTE_NAME="MacBook-Air")

    def test_destination_is_required(self):
        self.write(self.here, "a")
        self.assertIn("--same-path", self.send("mv2pro", "a", code=2))
        self.assertTrue((self.here / "a").exists())

    def test_missing_source_and_whole_home(self):
        self.send("cp2pro", "nope", "x", code=1)
        self.send("mv2pro", self.here, "x", code=1)

    # --- where things land

    def test_file_into_folder_and_rename(self):
        self.write(self.here, "a")
        (self.there / "Music").mkdir()
        self.send("cp2pro", "a", "Music")
        self.send("cp2pro", "a", "Music/b")
        self.send("cp2pro", "a", self.here / "Music/c")  # an expanded ~/Music/c
        self.assertEqual(set(self.files(self.there)), {"Music/a", "Music/b", "Music/c"})

    def test_folder_into_folder_and_rename(self):
        self.write(self.here, "Song/x/a")
        (self.there / "Music").mkdir()
        self.send("cp2pro", "Song/", "Music/")
        self.send("cp2pro", "-R", "Song", "New")
        self.send("cp2pro", "-T", "Song", "New")
        self.assertEqual(set(self.files(self.there)), {"Music/Song/x/a", "New/x/a"})

    def test_bad_destinations(self):
        self.write(self.here, "a")
        self.write(self.here, "b")
        self.write(self.there, "file")
        self.send("cp2pro", "a", "b", "missing", code=1)
        self.send("cp2pro", "a", "missing/", code=1)
        self.send("cp2pro", "a", "missing/name", code=1)
        self.send("cp2pro", "a", "b", "file", code=1)
        self.assertEqual(self.files(self.there), {"file": "data"})

    def test_same_path(self):
        self.write(self.here, "P/One/a")
        self.write(self.here, "P/Two/b")
        self.send("mv2pro", "--same-path", "P/One", "P/Two")
        self.assertEqual(set(self.files(self.there)), {"P/One/a", "P/Two/b"})
        self.send("cp2pro", "--same-path", "/etc/hostname", code=1)

    def test_same_name_twice(self):
        self.write(self.here, "x/a", "1")
        self.write(self.here, "y/a", "2")
        self.send("cp2pro", "x/a", "y/a", ".", code=1)
        self.assertEqual(self.files(self.there), {})

    def test_awkward_names(self):
        names = ["sp ace", "br[ack]et", "st*r", "qu'ote\"s", "$HOME", "-dash", "é", "co:lon",
                 "back\\slash", "new\nline", "back\\#134slash"]
        for name in names:
            self.write(self.here, f"in/{name}/{name}", name)
            self.write(self.there, "out [x]*/other")
        self.send("mv2pro", *[f"./in/{n}" for n in names], "out [x]*")
        for name in names:
            self.assertEqual((self.there / "out [x]*" / name / name).read_text(), name)
        self.assertEqual(list((self.here / "in").iterdir()), [])

    def test_links(self):
        self.write(self.here, "real", "text")
        (self.here / "link").symlink_to("real")
        self.write(self.here, "dir/a")
        (self.here / "dir/inner").symlink_to("a")
        self.send("cp2pro", "link", "dir", ".")
        self.assertFalse((self.there / "link").is_symlink())
        self.assertEqual((self.there / "link").read_text(), "text")
        self.assertTrue((self.there / "dir/inner").is_symlink())
        self.send("mv2pro", "link", "moved")
        self.assertTrue((self.there / "moved").is_symlink())
        self.assertTrue((self.here / "real").exists())

    # --- overwriting

    def test_conflicts(self):
        self.write(self.here, "d/a", "new version")
        self.write(self.here, "d/b")
        self.write(self.there, "d/a", "old")
        out = self.send("cp2pro", "d", ".", code=1)
        self.assertIn("-f to replace", out)
        self.assertEqual(self.files(self.there), {"d/a": "old"})
        self.send("cp2pro", "-n", "d", ".")
        self.assertEqual(self.files(self.there), {"d/a": "old", "d/b": "data"})
        self.send("cp2pro", "-f", "d", ".")
        self.assertEqual(self.files(self.there), {"d/a": "new version", "d/b": "data"})

    def test_same_content_with_another_date_is_no_conflict(self):
        self.write(self.here, "a")
        os.utime(self.write(self.there, "a"), (1, 1))
        self.send("cp2pro", "a", ".")

    def test_same_size_with_other_content_is_a_conflict(self):
        self.write(self.here, "a", "1234")
        os.utime(self.write(self.there, "a", "5678"), (1, 1))
        self.send("cp2pro", "a", ".", code=1)

    def test_link_in_place_of_file_is_a_conflict(self):
        self.write(self.here, "d/a")
        self.write(self.there, "x")
        (self.there / "d").mkdir()
        (self.there / "d/a").symlink_to("../x")
        self.send("cp2pro", "d", ".", code=1)

    def test_file_and_folder_never_replace_each_other(self):
        self.write(self.here, "d/a/deep")
        self.write(self.there, "d/a")
        self.send("cp2pro", "-f", "d", ".", code=1)
        self.write(self.here, "e/a")
        self.write(self.there, "e/a/deep")
        self.send("cp2pro", "-f", "e", ".", code=1)
        self.assertEqual(set(self.files(self.there)), {"d/a", "e/a/deep"})

    # --- moving

    def test_move(self):
        self.write(self.here, "d/a")
        self.write(self.here, "f")
        self.send("mv2pro", "d", "f", ".")
        self.assertEqual(set(self.files(self.there)), {"d/a", "f"})
        self.assertEqual(set(self.files(self.here)), {".Trash/d/a", ".Trash/f"})

    def test_move_keeps_originals_that_hold_skipped_files(self):
        self.write(self.here, "d/a", "new version")
        self.write(self.here, "f")
        self.write(self.there, "d/a", "old")
        self.send("mv2pro", "-n", "d", "f", ".")
        self.assertEqual(set(self.files(self.here)), {"d/a", ".Trash/f"})

    def test_move_keeps_everything_if_a_copy_is_wrong(self):
        self.write(self.here, "d/a", "1234")
        self.write(self.here, "f")
        # Same size and date, so the copy skips it; only the checksum shows it
        stat = (self.here / "d/a").stat()
        damaged = self.write(self.there, "d/a", "5678")
        os.utime(damaged, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        out = self.send("mv2pro", "d", "f", ".", code=1)
        self.assertIn("did not match", out)
        self.assertEqual(set(self.files(self.here)), {"d/a", "f"})

    def test_move_keeps_everything_if_rsync_fails(self):
        self.write(self.here, "d/a")
        real = subprocess.run(["which", "rsync"], capture_output=True, text=True).stdout.strip()
        fake = self.bin / "rsync"
        fake.write_text(f'#!/bin/sh\ncase "$*" in *--version*|*--server*|*--dry-run*) '
                        f'exec {real} "$@";; esac\nexit 23\n')
        fake.chmod(0o755)
        self.assertIn("exit 23", self.send("mv2pro", "d", ".", code=1))
        self.assertEqual(set(self.files(self.here)), {"d/a"})

    # --- other builds of rsync

    def filter_rsync(self, sed):
        """Put an rsync first on PATH whose dry-run output goes through sed."""
        real = subprocess.run(["which", "rsync"], capture_output=True, text=True).stdout.strip()
        fake = self.bin / "rsync"
        fake.write_text(f'#!/bin/sh\ncase "$*" in *--server*) exec {real} "$@";; '
                        f"*--dry-run*) {real} \"$@\" | sed -E '{sed}';; "
                        f'*) exec {real} "$@";; esac\n')
        fake.chmod(0o755)

    def test_macports_rsync_has_a_longer_change_code(self):
        self.filter_rsync(r"s/^(send2mac:[^|]*)([^|])\|/\1\2\2|/")
        for test in (self.test_conflicts, self.test_dry_run_changes_nothing,
                     self.test_move_keeps_everything_if_a_copy_is_wrong):
            for root in (self.here, self.there):
                subprocess.run(["find", root, "-mindepth", "1", "-delete"], check=True)
            with self.subTest(test.__name__):
                test()

    def test_stops_if_rsync_output_is_unreadable(self):
        self.write(self.here, "d/a", "new version")
        self.write(self.there, "d/a", "old")
        for sed in ("s/^send2mac:/other:/", "s/^send2mac:[^|]*/send2mac:?/", "/^send2mac:.*a$/d"):
            with self.subTest(sed):
                self.filter_rsync(sed)
                self.send("cp2pro", "-f", "d", ".", code=1)
                self.send("mv2pro", "-f", "d", ".", code=1)
                self.assertEqual(self.files(self.there), {"d/a": "old"})
                self.assertEqual(self.files(self.here), {"d/a": "new version"})

    # --- the rest

    def test_dry_run_changes_nothing(self):
        self.write(self.here, "d/a", "new version")
        self.write(self.here, "d/b")
        self.write(self.there, "d/a", "old")
        out = self.send("mv2pro", "--dry-run", "--same-path", "d")
        self.assertIn("2 files to send", out)
        self.assertEqual(self.files(self.there), {"d/a": "old"})
        self.assertEqual(set(self.files(self.here)), {"d/a", "d/b"})
        self.write(self.here, "p/q/r")
        self.send("cp2pro", "--dry-run", "--same-path", "p/q/r")
        self.assertFalse((self.there / "p").exists())

    def test_check(self):
        self.assertIn("Ready.", self.send("cp2pro", "--check"))

    def test_waits_for_a_sleeping_mac(self):
        self.write(self.here, "a")
        # The second is what macOS ssh sometimes says instead of a real reason
        for error in ("Operation timed out", "Undefined error: 0"):
            with self.subTest(error):
                self.write(self.here, "asleep")
                self.write(self.here, ".error", f"ssh: connect to host x port 22: {error}\n")
                self.assertIn("may be asleep", self.send("cp2pro", "a", "."))
                self.assertEqual(set(self.files(self.there)), {"a"})

    def test_sign_in_failure_does_not_retry(self):
        self.write(self.here, "a")
        out = self.send("cp2pro", "a", ".", code=1, FAKE_SSH_ERROR="Permission denied")
        self.assertIn("Remote Login", out)


if __name__ == "__main__":
    unittest.main()

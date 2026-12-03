"""Failure-oriented release tests; no GPU, downloads or publishing required."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'release'))
import release


def sample_plan():
    settings = release.manifest()
    return dict(schema=1, layout='full', repository=settings['repository'], tag=f'player-v0.41.0-r{settings["revision"]}',
                mpv_tag='v0.41.0', mpv_commit='a' * 40, config_commit='b' * 40,
                upstream_url='https://github.com/mpv-player/mpv/releases/tag/v0.41.0',
                build=settings, needed=True, channel='prerelease', source_verified=True)


def write_files(root, files):
    for name, contents in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)


def menu_report(binary, config_commit):
    return dict(ok=True, layout='full', renderer='d3d11-warp', media='local-h264-aac',
                player_sha256=hashlib.sha256(binary).hexdigest(), config_commit=config_commit)


class ReleaseChecks(unittest.TestCase):
    def test_local_patches_are_scoped_and_reject_external_paths(self):
        plan = sample_plan()
        self.assertTrue(release.selected_local_patches(plan))
        plan['mpv_tag'] = 'v0.42.0'
        self.assertEqual(release.selected_local_patches(plan), [])
        plan['build']['mpv_local_patches'] = {'v0.42.0': ['../external.patch']}
        with self.assertRaises(ValueError):
            release.selected_local_patches(plan)

    def test_official_stable_selection_rejects_nightly_and_prerelease(self):
        items = [dict(tag_name=tag, prerelease=pre, draft=False) for tag, pre in
                 [('git-release', False), ('20261016', False), ('v0.42.0-rc1', False),
                  ('v0.42.0', True), ('v0.41.0', False), ('v0.9.0', False)]]
        self.assertEqual(release.official_release(items)['tag_name'], 'v0.41.0')
        with self.assertRaises(ValueError):
            release.official_release(items, 'git-release')

    def test_annotated_tag_is_peeled_to_immutable_commit(self):
        with patch.object(release, 'api', side_effect=[
                {'object': {'type': 'tag', 'sha': 'a' * 40}},
                {'object': {'type': 'commit', 'sha': 'b' * 40}}]):
            self.assertEqual(release.resolve_commit('mpv-player/mpv', 'v0.41.0'), 'b' * 40)

    def test_archive_members_cannot_escape_or_include_private_state(self):
        for path in ('../local.conf', '/mpv.conf', 'scripts/../local.conf', 'C:/private',
                     'scripts\\..\\private', 'local.conf', 'files/history.log',
                     'scripts/cache/token', 'tools/__pycache__/private.pyc', '.github/workflows/test.yml',
                     'release/base/mpv.conf'):
            self.assertFalse(release.public_config(path), path)
        for path in ('mpv.conf', 'scripts/uosc/main.lua', 'local.conf.example', 'release/manifest.json'):
            self.assertTrue(release.public_config(path), path)

    def test_missing_vapoursynth_blocks_complete_player(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp)
            for name in ('mpv.exe', 'mpv.com'):
                (runtime / name).touch()
            with patch.object(release, 'run', side_effect=[' d3d11vpp description', ' gpu-next description']):
                with self.assertRaisesRegex(ValueError, 'vapoursynth'):
                    release.validate_capabilities(runtime, release.manifest())

    def test_process_failure_does_not_become_capability_success(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp)
            for name in ('mpv.exe', 'mpv.com'):
                (runtime / name).touch()
            with patch.object(release, 'run', side_effect=subprocess.CalledProcessError(1, 'mpv')):
                with self.assertRaises(subprocess.CalledProcessError):
                    release.validate_capabilities(runtime, release.manifest())

    def test_lua_and_missing_file_errors_are_failures_even_on_exit_zero(self):
        for line in ('[ 1][e][simple_mpv_webui] Lua error: missing socket',
                     '[ 1][f][cplayer] Cannot initialize', 'Failed to open file',
                     'Error loading module socket'):
            self.assertTrue(release.error_lines(line), line)
        self.assertFalse(release.error_lines('[ 1][v][cplayer] playing media'))

    def test_committed_snapshot_excludes_live_private_and_untracked_files(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp) / 'source', Path(temp) / 'target'
            source.mkdir()
            release.run(['git', 'init', source])
            (source / 'mpv.conf').write_text('idle=yes\n')
            (source / 'local.conf').write_text('private-token\n')
            (source / 'files').mkdir()
            (source / 'files/history.log').write_text('private-media\n')
            release.run(['git', '-C', source, 'add', '.'])
            release.run(['git', '-C', source, '-c', 'user.name=test', '-c', 'user.email=test@example.com',
                         'commit', '-m', 'fixture'])
            commit = release.run(['git', '-C', source, 'rev-parse', 'HEAD']).strip()
            (source / 'mpv.conf').write_text('changed-live-config\n')
            (source / 'input.conf').write_text('untracked\n')
            release.snapshot_config(source, commit, target)
            self.assertEqual((target / 'mpv.conf').read_text(), 'idle=yes\n')
            self.assertNotIn('private-token', (target / 'local.conf').read_text())
            self.assertFalse((target / 'input.conf').exists())
            self.assertFalse((target / 'files/history.log').exists())
            self.assertTrue((target / 'files').is_dir())

    def test_failed_or_mismatched_report_prevents_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            release.dump(root / 'release-info.json', sample_plan())
            report = root / 'report.json'
            args = argparse.Namespace(player=root, report=report, output=root / 'output')
            release.dump(report, {'passed': False})
            with self.assertRaises(ValueError):
                release.archive_release(args)
            release.dump(report, dict(passed=True, config_commit='c' * 40, mpv_commit='a' * 40))
            with self.assertRaises(ValueError):
                release.archive_release(args)
            self.assertFalse(args.output.exists())

    def test_stage_uses_committed_main_configuration_and_both_launchers(self):
        plan = sample_plan()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, runtime, output = root / 'source', root / 'runtime', root / 'stage'
            main = {'mpv.conf': b'include=~~/profiles.conf\n', 'input.conf': b'P cycle pause\n',
                    'script-opts/uosc.conf': b'border_radius=5\n'}
            launchers = {'release/start-mpv.cmd': b'@echo start\n', 'tools/first-setup.cmd': b'@echo setup\n'}
            write_files(source, {**main, **launchers, '.gitattributes': b'*.conf text eol=lf\n*.cmd text eol=lf\n',
                                 'release/base/mpv.conf': b'load-scripts=no\n'})
            release.run(['git', 'init', source])
            release.run(['git', '-C', source, 'add', '.'])
            release.run(['git', '-C', source, '-c', 'user.name=test', '-c', 'user.email=test@example.com',
                         'commit', '-m', 'fixture'])
            plan['config_commit'] = release.run(['git', '-C', source, 'rev-parse', 'HEAD']).strip()
            release.dump(root / 'plan.json', plan)
            (source / 'mpv.conf').write_bytes(b'# uncommitted override\n')
            runtime.mkdir()
            release.dump(runtime / 'build-info.json', dict(
                mpv_tag=plan['mpv_tag'], mpv_commit=plan['mpv_commit'],
                dependencies=dict(plan['build'], revision=plan['build']['revision'] - 1)))
            with patch.object(release, 'ROOT', source), \
                    patch.object(release, 'validate_capabilities', return_value='mpv ' + plan['mpv_tag'] + ' build'):
                release.package_release(argparse.Namespace(plan=root / 'plan.json', output=output, runtime=runtime))
            player = output / 'MPV'
            for name, contents in main.items():
                self.assertEqual((player / 'portable_config' / name).read_bytes(), contents)
            for name, contents in launchers.items():
                self.assertEqual((player / Path(name).name).read_bytes(), contents)
            self.assertFalse((player / 'portable_config/release/base').exists())
            self.assertEqual(list((player / 'portable_config/state').iterdir()), [])

    def test_archive_is_reopenable_and_does_not_ship_test_history(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            player = root / 'MPV'
            plan = sample_plan()
            release.dump(player / 'release-info.json', plan)
            config = player / 'portable_config'
            binary = b'mpv fixture'
            (player / 'mpv.exe').write_bytes(binary)
            private = ('files/history.log', 'cache/ai-subtitles/sample.srt',
                       'state/subtitle-api.json', 'scripts/subdir/local.conf')
            write_files(config, {'mpv.conf': b'idle=yes\n', 'local.conf': release.RELEASE_DEFAULTS,
                                 **{name: b'private fixture' for name in private}})
            menu_path = root / 'menu.json'
            menu = menu_report(binary, plan['config_commit'])
            release.dump(menu_path, menu)
            report = root / 'report.json'
            release.dump(report, dict(passed=True, config_commit='b' * 40, mpv_commit='a' * 40,
                                      files_sha256=release.fingerprint(player)))
            for output in (root / 'assets', player / 'assets'):
                with self.subTest(output=output):
                    args = argparse.Namespace(player=player, report=report, menu_report=menu_path, output=output)
                    release.archive_release(args)
                    archive = next(output.glob('*.zip'))
                    with zipfile.ZipFile(archive) as zipped:
                        self.assertIsNone(zipped.testzip())
                        self.assertNotIn('MPV/assets/' + archive.name, zipped.namelist())
                        for name in private:
                            self.assertNotIn('MPV/portable_config/' + name, zipped.namelist())
                        for name in ('files/screen/', 'cache/ai-subtitles/', 'cache/watch_later/'):
                            self.assertIn('MPV/portable_config/' + name, zipped.namelist())
                        self.assertEqual(zipped.read('MPV/portable_config/local.conf'), release.RELEASE_DEFAULTS)
                    self.assertEqual(json.loads((output / 'menu-report.json').read_bytes()), menu)

    def test_archive_rejects_optional_runtimes_private_settings_and_legacy_layout(self):
        for name, contents, reason in (
            ('components/model.dat', b'model', 'optional runtimes'),
            ('VSScript.dll', b'runtime', 'optional runtimes'),
            ('vs-plugins/plugin.dll', b'plugin', 'optional runtimes'),
            ('portable_config/local.conf', b'private overrides', 'public release defaults'),
            ('portable_config/mpv.conf', b'scripts-append=~~/release/base/extensions.lua\n', 'repository configuration'),
        ):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                player = root / 'MPV'
                write_files(player, {'portable_config/mpv.conf': b'idle=yes\n',
                                     'portable_config/local.conf': release.RELEASE_DEFAULTS})
                write_files(player, {name: contents})
                target = root / 'candidate.zip'
                with self.assertRaisesRegex(ValueError, reason):
                    release.write_player_zip(player, target)
                self.assertFalse(target.exists())

    def test_archive_requires_menu_report_for_the_full_player_and_release_rendering(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            player = root / 'MPV'
            binary = b'fixture binary'
            write_files(player, {'mpv.exe': binary})
            plan = sample_plan()
            release.dump(player / 'release-info.json', plan)
            args = argparse.Namespace(player=player, report=root / 'smoke.json',
                                      menu_report=root / 'menu.json', output=root / 'assets')
            release.dump(args.report, dict(passed=True, config_commit=plan['config_commit'],
                                           mpv_commit=plan['mpv_commit'], files_sha256=release.fingerprint(player)))
            with self.assertRaises(FileNotFoundError):
                release.archive_release(args)
            for field, value in [('ok', False), ('layout', 'base'), ('layout', 'isolated'),
                                 ('renderer', 'd3d11-auto'), ('media', 'lavfi-device'),
                                 ('player_sha256', '0' * 64), ('config_commit', 'c' * 40)]:
                with self.subTest(field=field, value=value):
                    release.dump(args.menu_report, {**menu_report(binary, plan['config_commit']), field: value})
                    with self.assertRaisesRegex(ValueError, 'full release menu check'):
                        release.archive_release(args)
                    self.assertFalse(args.output.exists())

    def test_relocation_checks_reports_using_the_original_release_format(self):
        base_conf = b'scripts-append=~~/release/base/extensions.lua\n'
        full_conf = b'#scripts-append=~~/release/base/extensions.lua\n'
        binary = b'fixture binary'
        current = menu_report(binary, sample_plan()['config_commit'])
        original = {key: value for key, value in current.items() if key not in ('layout', 'config_commit')}
        for revision, legacy, main, report, expected_error in (
            (1, True, full_conf, None, None),
            (2, True, full_conf, original, None),
            (7, True, base_conf, dict(original, layout='base'), None),
            (7, True, base_conf, dict(original, layout='full'), ValueError),
            (8, False, full_conf, current, None),
            (8, False, full_conf, dict(original, config_commit=current['config_commit']), ValueError),
            (8, False, full_conf, dict(original, layout='full'), ValueError),
            (8, False, full_conf, dict(current, config_commit='c' * 40), ValueError),
            (8, False, full_conf, None, FileNotFoundError),
            (8, False, base_conf, dict(current, layout='base'), ValueError),
        ):
            with self.subTest(revision=revision, report=report, main=main), tempfile.TemporaryDirectory() as temp:
                assets = Path(temp)
                plan = sample_plan()
                if legacy:
                    del plan['layout']
                plan['build']['revision'] = revision
                plan['tag'] = f'player-{plan["mpv_tag"]}-r{revision}'
                release.dump(assets / 'release-plan.json', plan)
                archive = assets / (plan['tag'] + '-windows-x64.zip')
                with zipfile.ZipFile(archive, 'w') as zipped:
                    zipped.writestr('MPV/release-info.json', json.dumps(plan))
                    zipped.writestr('MPV/portable_config/mpv.conf', main)
                    zipped.writestr('MPV/mpv.exe', binary)
                    zipped.writestr('MPV/start-mpv.cmd', b'@echo off\n')
                digest = release.hash_file(archive)
                (assets / 'SHA256SUMS').write_text(f'{digest}  {archive.name}\n', encoding='utf-8')
                if report is not None:
                    release.dump(assets / 'menu-report.json', report)

                def check_extracted_player(args):
                    self.assertEqual((args.player / 'mpv.exe').read_bytes(), binary)
                    release.dump(args.evidence / 'report.json', {'passed': True})

                args = argparse.Namespace(assets=assets, evidence=assets / 'evidence')
                with patch.object(release, 'check_release', side_effect=check_extracted_player) as playback:
                    if expected_error:
                        with self.assertRaises(expected_error):
                            release.check_archive(args)
                        playback.assert_not_called()
                    else:
                        release.check_archive(args)
                        playback.assert_called_once()
                        self.assertEqual(json.loads((assets / 'smoke-report.json').read_bytes())['archive_sha256'], digest)

    def test_published_release_is_never_clobbered_or_promoted(self):
        with tempfile.TemporaryDirectory() as temp:
            assets = Path(temp)
            plan = sample_plan()
            release.dump(assets / 'release-plan.json', plan)
            archive = assets / (plan['tag'] + '-windows-x64.zip')
            archive.write_bytes(b'fixture')
            release.dump(assets / 'smoke-report.json', dict(passed=True, config_commit='b' * 40,
                                                           mpv_commit='a' * 40, archive_sha256=release.hash_file(archive)))
            (assets / 'SHA256SUMS').write_text(release.hash_file(archive) + '  ' + archive.name + '\n')
            with patch.object(release, 'api', return_value={'draft': False}), patch.object(release, 'run') as commands:
                with self.assertRaisesRegex(ValueError, 'already exists'):
                    release.publish_release(argparse.Namespace(assets=assets))
                commands.assert_not_called()

    def test_changed_runtime_after_verification_prevents_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            player = root / 'player'
            release.dump(player / 'release-info.json', sample_plan())
            report = root / 'report.json'
            release.dump(report, dict(passed=True, config_commit='b' * 40, mpv_commit='a' * 40,
                                      files_sha256=release.fingerprint(player)))
            (player / 'mpv.exe').write_bytes(b'changed after verification')
            with self.assertRaisesRegex(ValueError, 'changed after verification'):
                release.archive_release(argparse.Namespace(player=player, report=report, output=root / 'assets'))

    def test_uncommitted_audit_plan_cannot_be_consumed(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'plan.json'
            plan = sample_plan()
            plan['source_verified'] = False
            release.dump(path, plan)
            with self.assertRaisesRegex(ValueError, 'uncommitted'):
                release.load_plan(path)

    def test_backports_are_scoped_to_the_exact_stable_tag(self):
        plan = sample_plan()
        self.assertTrue(release.selected_backports(plan))
        plan['mpv_tag'] = 'v0.42.0'
        self.assertEqual(release.selected_backports(plan), [])

    def test_backports_reject_mutable_refs(self):
        plan = sample_plan()
        plan['build']['mpv_backports'] = {'v0.41.0': ['master']}
        with self.assertRaisesRegex(ValueError, 'immutable'):
            release.selected_backports(plan)

    def test_subtitle_backport_changes_only_known_context(self):
        commit = '8ab3f8b66dcf2c2471f4dbba5cee21cda06843b7'
        text = ' {"secondary-sub-delay", OPT_DOUBLE(sub_delay[1])},\n     double sub_delay[2];\n+    float sub_scale[2];\n'
        adapted = release.adapt_backport(text, commit, 'v0.41.0')
        self.assertIn('OPT_FLOAT(sub_delay[1])', adapted)
        self.assertIn('+    float sub_scale[2];', adapted)
        self.assertEqual(release.adapt_backport(text, commit, 'v0.42.0'), text)
        with self.assertRaisesRegex(ValueError, 'Unexpected upstream patch context'):
            release.adapt_backport(text.replace('OPT_DOUBLE', 'OPT_UNKNOWN'), commit, 'v0.41.0')

    def test_missing_subtitle_scale_blocks_incompatible_player(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp)
            for name in ('mpv.exe', 'mpv.com'):
                (runtime / name).touch()
            with patch.object(release, 'run', side_effect=[
                    ' vapoursynth description\n d3d11vpp description', ' gpu-next description',
                    ' --sub-scale Float']):
                with self.assertRaisesRegex(ValueError, 'secondary-sub-scale'):
                    release.validate_capabilities(runtime, release.manifest())

    def test_missing_full_menu_report_blocks_publishing(self):
        with tempfile.TemporaryDirectory() as temp:
            assets = Path(temp)
            plan = sample_plan()
            release.dump(assets / 'release-plan.json', plan)
            archive = assets / (plan['tag'] + '-windows-x64.zip')
            archive.write_bytes(b'candidate')
            release.dump(assets / 'smoke-report.json', dict(passed=True, config_commit='b' * 40,
                                                           mpv_commit='a' * 40, archive_sha256=release.hash_file(archive)))
            (assets / 'SHA256SUMS').write_text(release.hash_file(archive) + '  ' + archive.name + '\n')
            with patch.object(release, 'api', return_value=None), patch.object(release, 'run') as commands:
                with self.assertRaises(FileNotFoundError):
                    release.publish_release(argparse.Namespace(assets=assets))
                commands.assert_not_called()

    def test_missing_log_fails_and_keeps_failure_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            args = argparse.Namespace(player=root, evidence=root / 'evidence')
            with patch.object(release, 'load_plan', return_value=sample_plan()), \
                    patch.object(release, 'validate_capabilities', return_value='mpv fixture'), \
                    patch.object(release, 'run', return_value=''):
                with self.assertRaisesRegex(ValueError, 'log missing'):
                    release.check_release(args)
            report = json.loads((args.evidence / 'report.json').read_text())
            self.assertIs(report['passed'], False)

    def test_error_log_with_success_marker_and_zero_exit_still_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            args = argparse.Namespace(player=root, evidence=root / 'evidence')

            def fake_process(command, **_kwargs):
                if any(str(part).endswith('mpv.com') for part in command):
                    (args.evidence / 'player.log').write_text('[e][webui] Lua error\nRELEASE SMOKE PASS:\n')
                return ''

            with patch.object(release, 'load_plan', return_value=sample_plan()), \
                    patch.object(release, 'validate_capabilities', return_value='mpv fixture'), \
                    patch.object(release, 'run', side_effect=fake_process):
                with self.assertRaisesRegex(ValueError, 'smoke test failed'):
                    release.check_release(args)
            report = json.loads((args.evidence / 'report.json').read_text())
            self.assertIs(report['passed'], False)
            self.assertTrue(report['errors'])


@unittest.skipUnless(os.environ.get('MPV_RELEASE_NATIVE_ROOT'), 'Set MPV_RELEASE_NATIVE_ROOT for a local CPU/script smoke test')
class NativeReleaseChecks(unittest.TestCase):
    def test_local_runtime_and_relocated_archive(self):
        """Exercise the gate with a local player and synthetic provenance, never publish."""
        runtime = Path(os.environ['MPV_RELEASE_NATIVE_ROOT']).resolve()
        with tempfile.TemporaryDirectory(prefix='mpv release native 中文 ') as temp:
            root = Path(temp)
            player = root / 'MPV'
            player.mkdir()
            for path in runtime.iterdir():
                if path.is_file() and path.name.lower() != 'vsscript.dll' and (
                        path.suffix.lower() == '.dll' or path.name in ('mpv.exe', 'mpv.com', 'ffmpeg.exe', 'ffprobe.exe')):
                    shutil.copy2(path, player / path.name)
            for name in ('lua', 'socket', 'mime'):
                shutil.copytree(runtime / name, player / name)
            config = player / 'portable_config'
            commit = release.run(['git', '-C', release.ROOT, 'rev-parse', 'HEAD']).strip()
            release.snapshot_config(release.ROOT, commit, config)
            # Exercise the public files under development, including new and removed files.
            changed = release.run(['git', '-C', release.ROOT, 'diff', '--name-only', '--no-renames', '-z', 'HEAD'])
            untracked = release.run(['git', '-C', release.ROOT, 'ls-files', '-o', '--exclude-standard', '-z'])
            for name in filter(release.public_config, (changed + untracked).split('\0')):
                source, staged = release.ROOT / name, config / name
                if source.is_file():
                    staged.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, staged)
                else:
                    staged.unlink(missing_ok=True)
            for launcher in (config / 'release/start-mpv.cmd', config / 'tools/first-setup.cmd'):
                shutil.copy2(launcher, player / launcher.name)
            plan = sample_plan()
            release.dump(player / 'release-info.json', plan)
            evidence = root / 'stage-evidence'
            release.check_release(argparse.Namespace(player=player, evidence=evidence))
            menu_path = evidence / 'menu-report.json'
            with menu_path.open('wb') as menu_output:
                subprocess.run([sys.executable, str(config / 'tools/tests/test_menu_ui.py'), '--full',
                                '--software-renderer', '--local-media'], check=True, timeout=210, stdout=menu_output)
            assets = player / 'assets'
            release.archive_release(argparse.Namespace(player=player, report=evidence / 'report.json',
                                                      menu_report=menu_path, output=assets))
            release.check_archive(argparse.Namespace(assets=assets, evidence=root / 'archive-evidence'))
            report = json.loads((assets / 'smoke-report.json').read_text(encoding='utf-8'))
            self.assertIs(report['passed'], True)
            self.assertIn('archive_sha256', report)
            kept = release.ROOT / 'cache/release-audit' / ('native-' + datetime.now().strftime('%Y%m%d-%H%M%S'))
            for name in ('stage-evidence', 'archive-evidence'):
                shutil.copytree(root / name, kept / name)
            release.dump(kept / 'test-scope.json', dict(
                fixture='Local development player, synthetic release provenance; never a stable-source build',
                version=report['version'], passed=True))
            print('Native fixture evidence: ' + str(kept))


if __name__ == '__main__':
    unittest.main()

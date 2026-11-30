#!/usr/bin/env python3
"""Prepare and verify bounded site updates including approved 6D gallery photos."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from pathlib import Path
import json
import os
import re
import subprocess
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / '_new_site_text_patch.json'
BACKUP = ROOT / '_new_site_remote_backup'
ORIGIN = 'https://liniyasporta.ru'
ALLOWED = re.compile(r'new-site/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:html|css|js|json)')
NEW_TRAINER_IMAGE = re.compile(r'new-site/assets/trainers/[A-Za-z0-9_.-]+-([a-f0-9]{10})\.(?:webp|jpg)')
NEW_TRAINER_HTML = re.compile(r'new-site/trainers/[a-z0-9-]+/index\.html')
NEW_FITBOXING_HTML = 'new-site/directions/fitboxing/index.html'
NEW_CLUB_MEDIA = re.compile(r'new-site/assets/images/6d-(?:01|03|04|08|10|13|17|23|41|81|82|111)-[a-z0-9-]+-20261105\.jpg')
NEW_GRADED_CLUB_IMAGE = re.compile(r'new-site/assets/images/club-photo-(?:konnoi|kuibysheva)-[a-z0-9-]+-([a-f0-9]{10})\.webp')
NEW_MASSAGE_HEROES_IMAGE = re.compile(r'new-site/assets/images/massage-heroes-6d-(?:480|800|1672)-([a-f0-9]{10})\.webp')
NEW_FITBOXING_IMAGE = re.compile(r'new-site/assets/images/fitboxing-(?:hero|mobile|coach|emotion|zone|impact|kick|logo-white|logo-dark)-([a-f0-9]{10})\.webp')
NEW_CAMPAIGN_IMAGE = re.compile(r'new-site/assets/campaigns/black-friday-2026-(?:hero|card|mobile)\.webp')
NEW_FITNESS_POSTER = re.compile(r'new-site/assets/images/fitness-hero-([a-f0-9]{10})\.jpg')
NEW_FITNESS_VIDEO = re.compile(r'new-site/assets/video/fitness-hero-([a-f0-9]{10})\.mp4')
NEW_FITBOXING_VIDEO = re.compile(r'new-site/assets/video/fitboxing-(?:desktop|mobile)-([a-f0-9]{10})\.mp4')
NEW_TORNADO_LOGO = re.compile(r'new-site/directions/mma/tornado/assets/tornado-official-(dark|light)\.png')
NEW_TORNADO_COACH = re.compile(r'new-site/directions/mma/tornado/assets/coach-pasechnik-([a-f0-9]{10})\.webp')
NEW_TORNADO_FAVICON = re.compile(r'new-site/directions/mma/tornado/assets/tornado-favicon-(32|180)-([a-f0-9]{10})\.png')
TORNADO_LOGO_HASHES = {'dark': 'd80e2295f6d51d850756f8f0e5dcb40f326931db1237d15cf86349958815ba5a', 'light': 'fda16661dd713a0d2ba1893f3339e77ec1c749f149d56f3f57cad374e00105a3'}

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()

def prepare():
    base, commit = os.environ['PATCH_BASE_SHA'], os.environ['GITHUB_SHA']
    if not all(re.fullmatch('[a-f0-9]{40}', value) for value in [base, commit]):
        raise SystemExit('Invalid patch commit identifiers.')
    rows = git('diff', '--name-status', '--no-renames', base, commit, '--', 'new-site/').splitlines()
    if not 1 <= len(rows) <= 50:
        raise SystemExit('Bounded update must contain 1–50 public files.')
    files, size = [], 0
    for row in rows:
        status, path = row.split('\t', 1)
        source = ROOT / path
        new_trainer_image = status == 'A' and NEW_TRAINER_IMAGE.fullmatch(path)
        new_club_media = status == 'A' and NEW_CLUB_MEDIA.fullmatch(path)
        new_fitness_poster = status == 'A' and NEW_FITNESS_POSTER.fullmatch(path)
        new_video = status == 'A' and (NEW_FITNESS_VIDEO.fullmatch(path) or NEW_FITBOXING_VIDEO.fullmatch(path))
        new_graded_club_image = status == 'A' and NEW_GRADED_CLUB_IMAGE.fullmatch(path)
        new_massage_heroes_image = status == 'A' and NEW_MASSAGE_HEROES_IMAGE.fullmatch(path)
        new_fitboxing_image = status == 'A' and NEW_FITBOXING_IMAGE.fullmatch(path)
        new_campaign_image = status == 'A' and NEW_CAMPAIGN_IMAGE.fullmatch(path)
        new_tornado_logo = status == 'A' and NEW_TORNADO_LOGO.fullmatch(path)
        new_tornado_coach = status == 'A' and NEW_TORNADO_COACH.fullmatch(path)
        new_tornado_favicon = status == 'A' and NEW_TORNADO_FAVICON.fullmatch(path)
        new_image = new_trainer_image or new_club_media or new_fitness_poster or new_campaign_image or new_tornado_logo or new_tornado_coach or new_tornado_favicon or new_graded_club_image or new_massage_heroes_image or new_fitboxing_image
        new_media = new_image or new_video
        new_profile = status == 'A' and NEW_TRAINER_HTML.fullmatch(path)
        new_fitboxing = status == 'A' and path == NEW_FITBOXING_HTML
        existing_text = status == 'M' and (ALLOWED.fullmatch(path) or path == 'new-site/sitemap.xml')
        if (not (existing_text or new_media or new_profile or new_fitboxing) or '..' in Path(path).parts
                or not source.is_file() or source.is_symlink()
                or not source.resolve().is_relative_to(ROOT)):
            raise SystemExit('Unsupported text update path or change: ' + row)
        body = source.read_bytes()
        if new_media or new_profile or new_fitboxing:
            if new_image:
                valid_webp = path.endswith('.webp') and body.startswith(b'RIFF') and body[8:12] == b'WEBP'
                valid_jpeg = path.endswith('.jpg') and body.startswith(b'\xff\xd8') and body.endswith(b'\xff\xd9')
                valid_tornado_png = (new_tornado_logo and body.startswith(b'\x89PNG\r\n\x1a\n')
                                     and sha256(body).hexdigest() == TORNADO_LOGO_HASHES[new_tornado_logo.group(1)])
                valid_tornado_favicon = (new_tornado_favicon and body.startswith(b'\x89PNG\r\n\x1a\n')
                                          and len(body) >= 24 and body[12:16] == b'IHDR'
                                          and int.from_bytes(body[16:20], 'big') == int(new_tornado_favicon.group(1))
                                          and int.from_bytes(body[20:24], 'big') == int(new_tornado_favicon.group(1))
                                          and sha256(body).hexdigest()[:10] == new_tornado_favicon.group(2))
                if (not (valid_webp or valid_jpeg or valid_tornado_png or valid_tornado_favicon)
                        or (new_trainer_image and new_trainer_image.group(1) != sha256(body).hexdigest()[:10])
                        or (new_fitness_poster and new_fitness_poster.group(1) != sha256(body).hexdigest()[:10])
                        or (new_massage_heroes_image and (not valid_webp or new_massage_heroes_image.group(1) != sha256(body).hexdigest()[:10]))
                        or (new_fitboxing_image and (not valid_webp or new_fitboxing_image.group(1) != sha256(body).hexdigest()[:10]))
                        or (new_graded_club_image and (not valid_webp or new_graded_club_image.group(1) != sha256(body).hexdigest()[:10]))
                        or (new_tornado_coach and (not valid_webp or new_tornado_coach.group(1) != sha256(body).hexdigest()[:10]))):
                    raise SystemExit('Invalid or incorrectly fingerprinted trainer/fitness image: ' + path)
            elif new_video:
                if (len(body) < 32 or body[4:8] != b'ftyp'
                        or new_video.group(1) != sha256(body).hexdigest()[:10]):
                    raise SystemExit('Invalid or incorrectly fingerprinted fitness video: ' + path)
            elif new_fitboxing:
                if (not body.startswith(b'<!doctype html>')
                        or b'<html lang="ru">' not in body
                        or (ORIGIN + '/directions/fitboxing/').encode() not in body):
                    raise SystemExit('Invalid new Fitboxing page: ' + path)
            elif (not body.startswith(b'<!doctype html>')
                  or b'<html lang="ru">' not in body
                  or (ORIGIN + '/trainers/' + source.parent.name + '/').encode() not in body):
                raise SystemExit('Invalid new trainer profile: ' + path)
            try:
                request = Request(ORIGIN + '/' + path.removeprefix('new-site/') + '?before=' + commit,
                                  headers={'Cache-Control': 'no-cache'})
                with urlopen(request, timeout=35) as response:
                    if sha256(response.read()).hexdigest() != sha256(body).hexdigest():
                        raise SystemExit('New image URL already contains different content: ' + path)
            except HTTPError as error:
                if error.code != 404:
                    raise
        size += len(body)
        per_file_limit = (8 * 1024 * 1024 if new_video else
                          2 * 1024 * 1024 if new_club_media else 512 * 1024)
        if len(body) > per_file_limit or size > 16 * 1024 * 1024:
            raise SystemExit('Bounded site update exceeds its size limit; use a full deployment.')
        files.append({'path': path, 'remote': path.removeprefix('new-site/'),
                      'before_blob': None if (new_media or new_profile or new_fitboxing) else git('rev-parse', base + ':' + path),
                      'sha256': sha256(body).hexdigest()})
    PLAN.write_text(json.dumps({'base': base, 'commit': commit, 'files': files}, indent=2))
    backup_commands, upload_commands = [], []
    # Publish new media before any HTML/CSS/JS file can reference it.
    for item in sorted(files, key=lambda value: (value['before_blob'] is not None, value['remote'])):
        relative = item['remote']
        destination = BACKUP / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if item['before_blob'] is not None:
            backup_commands.append(f'get "{relative}" -o "_new_site_remote_backup/{relative}";')
        if item['before_blob'] is None and relative.startswith('assets/campaigns/'):
            upload_commands.append('mkdir -p "assets/campaigns";')
        if item['before_blob'] is None and (relative == 'directions/fitboxing/index.html' or (relative.startswith('trainers/') and relative.endswith('/index.html'))):
            upload_commands.append(f'mkdir -p "{Path(relative).parent.as_posix()}";')
        upload_commands.append(f'put "{item["path"]}" -o "{relative}";')
    (ROOT / '_new_site_patch_backup.lftp').write_text('\n'.join(backup_commands) + '\n')
    (ROOT / '_new_site_patch_upload.lftp').write_text('\n'.join(upload_commands) + '\n')
    print(f'Prepared {len(files)} public files, {size} bytes. New images and video upload before text references.')

def verify_backup():
    plan = json.loads(PLAN.read_text())
    for item in plan['files']:
        if item['before_blob'] is None:
            continue
        body = (BACKUP / item['remote']).read_bytes()
        blob = sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest()
        if blob != item['before_blob']:
            raise SystemExit('Hosting differs from the expected version; no upload authorized: ' + item['remote'])
    print('All downloaded backup files match the expected previous commit. Upload may proceed.')

def verify_live():
    plan = json.loads(PLAN.read_text())
    def check(item):
        request = Request(ORIGIN + '/' + item['remote'] + '?patch=' + plan['commit'],
                          headers={'Cache-Control': 'no-cache'})
        with urlopen(request, timeout=35) as response:
            body = response.read()
        if sha256(body).hexdigest() != item['sha256']:
            raise SystemExit('Published file does not match: ' + item['remote'])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check, plan['files']))
    print(f'All {len(plan["files"])} updated public files match over HTTPS.')

if __name__ == '__main__':
    actions = {'prepare': prepare, 'verify-backup': verify_backup, 'verify-live': verify_live}
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        raise SystemExit('Choose prepare, verify-backup, or verify-live.')
    actions[sys.argv[1]]()

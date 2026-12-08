"""Generated at build time; do not edit."""
import hashlib
import json
from pathlib import Path

FINGERPRINT = "d4931dd41d0801f71da2b99bfa1d151abc964ca9b82c3d8075744821108acfea"
VERSION = "0.2.0-beta011"
FILES = {
  "__init__.py": "2da06d3bb158de5c2a6c1c526370c5a006f5b481488029e9bb56a42473c97264",
  "brand/LICENSE": "4d3259fe55dcc5578554243e1e8cf32d5984cee790c67f3988bc6bda18bd84d4",
  "brand/README.md": "364b91c06ddd52ad80b2508292a546ef38743088a7f0de2fb422bba12a10dc31",
  "brand/icon.png": "277b88b19984f658f16436f84d1ab7f9283374e0daa94859acba815e8650a766",
  "brand/icon.svg": "9a7ddade32a9505f5e939ffb4fe196027a319be7f408b1f57fb56775488f3600",
  "brand/icon@2x.png": "6260f35af4c4755399dce5e2a60a25d9e8dedc5e6eb34ecdb3716a9ae0a03523",
  "config_flow.py": "bc3b64895b0357da5900b56df15ad29c6aa6b16cf1453cf8ef9a9e7440327549",
  "const.py": "8e183085420e224d43727ed13bb982412ef5436e43ab66ca04e5fc9f20122b7c",
  "filter_model.py": "9d30692a44bac917f0be350e4336b2d6317a1ed737a7ec947603f8047fad548d",
  "filters.py": "70de6e3f277224f85df80913a001c554e7872cd559ece49194315398bfcb4197",
  "frontend/assets/barrier-three-stage.png": "dfb3b270dae8fa626edf73a86581966b3e257d16379f0bd3f905f4981edc77b1",
  "frontend/assets/elka-cabinet.png": "26a16afd0a33c1260ed3590c4535493640453c42091ad6b392f417f336bfd982",
  "frontend/assets/main-filter.png": "7e97e9c16ecc1f1112b0f9df454a7055021eb328bc4203e34da1e08aab96b8d9",
  "frontend/src/overview-model.js": "6421dcf9ab5348adba0d24cf53583952aab42aab06a8c426353858800525628c",
  "frontend/src/overview-ui.js": "5381a1fb519c05cd18d41ec58824bb8b9edea857c47c2ef2ee89bd0f4d23cff6",
  "frontend/src/softening-ui.js": "bf2c21cd2e1c49cf4547ab2d89fec6cfac8a4dbe905df02b0af04b33920f2e81",
  "frontend/src/styles.css": "ebefe429728e15b683b1c5ae69b89ffbe13ef346ebf54c5ff6a2fb49c806e5e6",
  "frontend/src/treatment-ui.js": "a43b400f3c56046b774008e98a23e71aafea551495a733e875839d334405b4c5",
  "frontend/src/water-treatment-panel-core.js": "43a5c4b25581afeb3010d22432dc06d342864c846fe403a78b28b0347b368346",
  "frontend/src/zoom-controller.js": "1358fdbf7835bab7adcb9e54d46af803568a7957a74a32fc8bad4382b8016b4e",
  "frontend/water-treatment-panel.js": "619de13c36dba85c6bbcab12adf2579a493450546227d8496173fd5dd8686f60",
  "journal_storage.py": "5744e1507ae9374baf961d134af36eccb133aa1a87cbeabc26ff297b933b2f61",
  "manifest.json": "fe6cf578f57c3e7f6bec679cac7e1e6595b0be1e393089acbbb119d84e48519c",
  "migration.py": "584e541f0c5f227966b02818a85f59bcc82117872f3e698d92861fdae94749d2",
  "notification_model.py": "0fd59637c1e9724514944dfa292d5781797a0a0f7fb0537d69dbad3ac636dc7b",
  "notifications.py": "30949bc6218401201f0df533b28b9f5b504c757fda2931e00f904d7f376399c9",
  "panel.py": "8898746aa52149761f75dc71d50d74ac46907d53e9f8b60f607b419f12fa182e",
  "panel_manifest.json": "9aafad63bbac64d655e038f8b4079c344f4e02e4137a6064fe5bbcb2a6b2fb41",
  "salt_model.py": "71fa06a4d79be9cf052228b6b92495b0dfad619fa27fecb7f55250b430448544",
  "strings.json": "af0fc187ef84e89e3bc46a0f2c780a74d9fb1da358a83ce3fa9f32c389b77784",
  "translations/en.json": "81cbd13e2534fb11e36b9182ace5b6051227769098e14d3028463b2103056527",
  "translations/ru.json": "6538d3da03e6ade7bd1c8e236511dacc581a00ac63dbe3592823862892731c61",
  "treatment_model.py": "73c1bd5966412d278de988044f2b0b301f71458c308ebb8eefe25ad19de11dd9"
}

def verify_package(root):
    """Check imported identity against the installed package; run in executor."""
    root = Path(root)
    try:
        manifest = json.loads((root / 'notification_build.json').read_text(encoding='utf-8'))
        if manifest != {'schema_version': 1, 'version': VERSION, 'fingerprint': FINGERPRINT, 'files': FILES}:
            return False
        actual = {path.relative_to(root).as_posix() for path in root.rglob('*')
                  if path.is_file() and '__pycache__' not in path.parts
                  and not path.name.endswith('.pyc')
                  and path.name not in ('notification_build.json', '_notification_build.py')}
        return actual == set(FILES) and all(
            hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
            for name, digest in FILES.items())
    except (OSError, ValueError, TypeError):
        return False

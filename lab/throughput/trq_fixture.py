"""Exact inherited source preservation and historical PEU replay only."""
from pathlib import Path
import sys,hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"lab/bounded"))
import btr_fixture as fx
BLOBS={
    "docs/research/RQ-001/BTR-001-v0.1.0.md": "a6830f48e0462cda7679acf33eee5699fd2681c1",
    "docs/research/RQ-001/C-001-v0.1.0.md": "b87ec66cc9db1e162df7937e20da15b884ba2e6f",
    "docs/research/RQ-001/DC-001-v0.1.0.md": "3cccf9e100606a80170440fd30da8159fab65cdd",
    "docs/research/RQ-001/EI-001-v0.1.0.md": "2cee2383a3b18cfa4cc6d5cef5692bcf6482f536",
    "docs/research/RQ-001/FR-001-v0.1.0.md": "c0a1f39169a5d89f190d5d8ae49dacd0d8f58f69",
    "docs/research/RQ-001/H-001-v0.1.0.md": "0324b144e992cbc647dfe57bbc0d6756c2d4df2a",
    "docs/research/RQ-001/H-001-v0.1.1.md": "b4c62ec287ff1ca44c97bd7ab2502c6e34573835",
    "docs/research/RQ-001/H-002-v0.1.0.md": "0a934620be8e28b9b5b6b93a28a4a52386533fca",
    "docs/research/RQ-001/IFP-001-v0.1.0.md": "b6c5d2585b914af84cc52219806c9572e7f09cc6",
    "docs/research/RQ-001/O-001-v0.1.0.md": "2f41e4f1fff8eed1118c1dfe504e0b361bd8c350",
    "docs/research/RQ-001/P-001-v0.1.0.md": "d535a81e19db4d4a77d0d16955ef7d36ac43af91",
    "docs/research/RQ-001/P-001-v0.2.0.md": "b587b0e24eff3731b150f5c1d2328a72bccc34ad",
    "docs/research/RQ-001/PEU-001-v0.1.0.md": "bc774bb866be8464f8356ec9501cfd26d2d5c26b",
    "docs/research/RQ-001/PRD-001-v0.1.0.md": "a77b0deb24b9bf51d8f8752cdb4d3baf6c2c701c",
    "docs/research/RQ-001/RA-001-v0.1.0.md": "bd1a5fba9b65ae056ac2362116c495c230cc3016",
    "docs/research/RQ-001/RS-001-v0.1.0.md": "2c2c762c70c0d3ae796594c136f23327d995eccd",
    "docs/research/RQ-001/SOURCES-v0.1.0.md": "9c96dc77431667a765e57e7a664aba24869920d2",
    "docs/research/RQ-001/VP-001-v0.1.0.md": "2cdf3ba635b07be64e50d3f0908087a903de0e6f",
    "docs/research/RQ-001/W-001-v0.1.0.md": "8f9e20e00448368f6acb31234a5c468417ef0147",
    "lab/bounded/README.md": "73202c30fa20e2e230820b7be7b85d9c6d93b325",
    "lab/bounded/btr_fit_worker.py": "4a606e65755a2f424c06102bfe71a8cacbe8bcfe",
    "lab/bounded/btr_fixture.py": "c5754b533855bc4dfc62f26c3186732182d2149b",
    "lab/bounded/btr_resident.py": "691867f48d76f7215e41e9de992e0486a03a29cb",
    "lab/bounded/btr_run.py": "78bf8d051365148bec34bc9c5eccf2c811092b8b",
    "lab/bounded/btr_scale.py": "0da5c31190a38b1a8e7f1f33968987b0b8bf1d98",
    "lab/bounded/btr_training.py": "1f4dbebaac124a81ee0a8442cd5ef405902e4626",
    "lab/bounded/btr_wire.py": "bb68690f809eb0e1dbbbd7f0aa9d6509305d69fb",
    "lab/bounded/btr_worker.py": "70eb5cbd6ec4b4a7017f0ecf1f4635765c4e47f4",
    "lab/bounded/test_bounded.py": "759c38f1c4308bb237146e9f6d2685725bd024d5",
    "lab/comparators/README.md": "89b54c68176688e19442989f3fc945396bd1f45a",
    "lab/comparators/benchmark.py": "3305d462d94bd83b8b66e1ea9b5f4791170cb276",
    "lab/comparators/fixtures.py": "05d158b10b8281a187c1b8f4595046b19124d6bc",
    "lab/comparators/model.py": "f1d52d17ebd49f5af4d822bdce446995980e1c71",
    "lab/comparators/test_comparators.py": "d40f12b8e51f41ada8583965c6810bbb9d4e412a",
    "lab/comparators/worker.py": "955cc4ef9819eaaa6d4869cda08d915d6a57e0cf",
    "lab/custody/README.md": "17ed83356b6c33edf53e8d3a90f447de8266b7e8",
    "lab/custody/dataset.py": "88ada8ea093db922bb2845ad79bc361036589f06",
    "lab/custody/evaluator.py": "42d3aaf903d488999692657a55c83eaa94eca4a2",
    "lab/custody/sandbox_entry.py": "4e89e75d4cf06dc2a01d840a84cb9beb9f8be5b3",
    "lab/custody/test_custody.py": "4859d6c77c3c5606f508d0d2f7b8390dbff071d3",
    "lab/efficiency/README.md": "40a674a2ba23c876bb3bbf273e43e21742ee7444",
    "lab/efficiency/compute.py": "685c192c714f63d19ce68757f75372d57aabd6e6",
    "lab/efficiency/data.py": "35476f7d258bbbccd60bc45c34f0480e8f99089d",
    "lab/efficiency/fit.py": "785ae8308d7e995385cb9dd734c9cfb2b7de72fd",
    "lab/efficiency/fit_worker.py": "593fc152494a013098ca649a7ea3f918717d1b8a",
    "lab/efficiency/peu_supervised.py": "f53df989b50f7b5d2a3450852397969e1059eea8",
    "lab/efficiency/run.py": "6bd97eaf26ddf70706e488c7f830126fa8d13048",
    "lab/efficiency/test_efficiency.py": "6efbb0746c7075af1c22162f70473ec4788e5f69",
    "lab/efficiency/worker.py": "7eb034352d81ca834b616ba15d7d462d566ef447",
    "lab/pilot/README.md": "341694364bf08e75b1620d86fda44e79f4796f4f",
    "lab/pilot/fit_worker.py": "711e50840d9ef3426dbdb759982b93a288b4d042",
    "lab/pilot/metrics.py": "a346de2637a370aefe8533def783dcd04b821780",
    "lab/pilot/pilot_data.py": "3ba96cfae7d10464121f814a244dc6a9a38a4eaf",
    "lab/pilot/pilot_model.py": "1da88efee9a92f6b0d394bc1e7d0632aa9d98114",
    "lab/pilot/run.py": "0f0ca3691b246d243a1a1612840a2c0d98139036",
    "lab/pilot/supervisor.py": "7c4d5ac37c61773842c33ec35bf00e42b3e89edb",
    "lab/pilot/test_pilot.py": "b2d57a3ecbc55280810e8b154ae873edb47959f4",
    "lab/pilot/worker.py": "6250fc35a85578c9f464f778b3f63de6c7262172",
    "lab/planning/README.md": "c0d571bc9477fda01870c37731a5417626976c9f",
    "lab/planning/exposure.py": "9e0f39c9f8131b4fee2550f062dad088d1c3372b",
    "lab/planning/precision.py": "3d68168eb9c4104c8219ece9fd351d1477544655",
    "lab/planning/resources.py": "47b9ae600d7374f15aa54fc7e37c189fba2f3b33",
    "lab/planning/run.py": "024fa90ccba021ea7afb9b3f5f52ef37c889820a",
    "lab/planning/test_planning.py": "6131538430ff84276bc4a76bdee99dc226ce727d",
    "lab/remediation/README.md": "229c7c125caed8281f7a1c1d98273d9f5b30eaeb",
    "lab/remediation/development.py": "998a4ae3029c926f87bf16d91e6374d735b7c195",
    "lab/remediation/diagnostics.py": "c7f395d17b3eb3ff5febb12c91c9107c57f34062",
    "lab/remediation/fit_worker.py": "2e8788658a54d06bb641fb444be3df89df667608",
    "lab/remediation/risk.py": "d31807591a17754d173d6a649e19791f0afd3a07",
    "lab/remediation/run.py": "09652eacaa916c5395a0e7244d10d8c0a63c122b",
    "lab/remediation/supervised.py": "4b96edc5802b92cefcc887cb3c51468b18160a9d",
    "lab/remediation/test_remediation.py": "c449c40164a28dded99eaa288458ecbe731afcdb",
    "lab/remediation/worker.py": "3083311fd5b2a7fa6203d46c74a3d289fc636e03",
    "lab/w001/README.md": "75d70e71a6a5d996209412615c122d9a3adcb13b",
    "lab/w001/oracle.py": "39e073cc292f4523c6e6a90df6c1171df9abb544",
    "lab/w001/test_conformance.py": "fcb1d3dbca42e54e6663fbaa320fcd5773b2e87b",
    "lab/w001/world.py": "3bbcf83f01313c89b8ed4ed9d23e818ba5bae4ba"
}
BASE="56a898e910cf46ce12c0c292df69732dde463ed0"
def verify():
    for path,sha in BLOBS.items():
        raw=(ROOT/path).read_bytes()
        if hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()!=sha:raise ValueError("inherited blob drift: "+path)
    return fx.verify()
def replay():
    verify()
    return fx.replay()

"""Apply the common 76 C experiment limit to verified final Debian payloads."""
from hashlib import sha256

LIMIT_MC = 76000
# Input and output SHA256. These are final service payloads, after profile patches.
FILES = {
    'platform/startup.py': (
        'f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee',
        'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f'),
    'hdmi/startup.py': (
        'e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8',
        '5076b72bdf1780bfb0bc6fc22e236fd5b70f66ecc5f77637ebf4db2ce992fe3e'),
    'trial/hdmi.py': (
        '8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5',
        'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'),
    'e850-debug-kinfo.py': (
        '7717b8a93a16684f2c37273c4ec662bca5a509f236cffe074bb55de6e00720d8',
        'dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646'),
    'e850-wlan-boot.py': (
        '6fb25c8e783298d4924f125cf061f8706476b606540fb116f21ea3180d3afdd5',
        '07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074'),
}


def migrate(name, data):
    before, after = FILES[name]
    digest = sha256(data).hexdigest()
    if digest == after:
        return data
    if digest != before:
        raise ValueError(f"unrecognized service payload {name}")
    old, new = FILES["platform/startup.py"]
    limit = str(LIMIT_MC).encode("ascii")
    result = (data.replace(b"<55000", b"<" + limit)
              .replace(b"< 55000", b"< " + limit)
              .replace(b"<=44000", b"<" + limit)
              .replace(b"<= 44000", b"< " + limit)
              .replace(old.encode(), new.encode()))
    if sha256(result).hexdigest() != after:
        raise ValueError(f"unexpected thermal policy output {name}")
    compile(result, name, "exec")
    return result

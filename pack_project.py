from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).parent
source=ROOT/'native'
files=[(x,x.relative_to(source).as_posix()) for x in source.rglob('*') if x.is_file() and '.pbi' not in x.parts]
files.extend((ROOT/n,n) for n in ['README.md','simulate.py','audit.sql'])
with ZipFile(ROOT/'ServiceCost-PowerBI.zip','w') as z:
    for path,name in sorted(files,key=lambda pair:pair[1]):
        marker=ZipInfo(name,(2025,1,1,0,0,0));marker.external_attr=0o644<<16
        z.writestr(marker,path.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
with ZipFile(ROOT/'ServiceCost-PowerBI.zip') as z:
    assert z.testzip() is None
    print(f'{len(z.namelist())} archive entries')

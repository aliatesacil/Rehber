#!/usr/bin/env python3
"""Real App HTTP contract with a stored synthetic MP3 engine result; no network/OCR run."""
import io
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'service'))
from app import App
class FixtureEngine:
    def convert(self,jpeg):
        assert jpeg==b'jpeg'
        return (root/'release/v03/reports/ocr-test.mp3').read_bytes()
response=[]
app=App('a1'*32,FixtureEngine())
body=b''.join(app(dict(PATH_INFO='/v1/read',REQUEST_METHOD='POST',HTTP_AUTHORIZATION='Bearer '+'a1'*32,
    HTTP_X_REQUEST_ID='01'*16,CONTENT_TYPE='image/jpeg',CONTENT_LENGTH='4',**{'wsgi.input':io.BytesIO(b'jpeg')}),
    lambda status,headers:response.extend([status,headers])))
assert response[0]=='200 OK'
wire=('HTTP/1.1 '+response[0]+'\r\n'+''.join(k+': '+v+'\r\n' for k,v in response[1])+'Connection: close\r\n\r\n').encode('ascii')+body
path=root/'hardware/v10/electrical/reports/ocr-http-fixture.bin'
path.write_bytes(wire)
print('App success headers + stored synthetic speech fixture:',len(wire),'bytes; no live OCR/TLS')

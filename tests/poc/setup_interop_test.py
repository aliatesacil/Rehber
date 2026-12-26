"""Phone -> wristband first setup, end to end across the two real implementations.

The Android encoder (apps/android/.../SetupBlob.java) builds the RST1 blob and its BLE frames;
the wristband decoder (firmware/poc/AgentLink.h: SetupAssembler + parseSetupBlob + mergeSetup)
reassembles and parses them. Both run here unchanged, so a drift in either side of
docs/architecture/TELEFONSUZ_AJAN.md section 3 fails this test. Needs javac (JDK 17+) and g++.
"""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SETUP_BLOB = ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik/SetupBlob.java'
JDK_BIN = ROOT / '.tools/java/usr/lib/jvm/java-21-openjdk-amd64/bin'

PEM = '-----BEGIN CERTIFICATE-----\n' + 'MIIB' * 60 + '\n-----END CERTIFICATE-----\n'

JAVA_DRIVER = r'''
import org.rehber.bileklik.SetupBlob;
import java.util.Arrays;
public final class Driver {
  public static void main(String[] a) {
    SetupBlob.Settings s = new SetupBlob.Settings();
    if (a[0].equals("reset")) {
      s.factoryReset = true;
      s.profile = 3;
    } else {
      s.wifi.add(new SetupBlob.WifiNetwork("Ev Ağı", "parola123"));
      s.wifi.add(new SetupBlob.WifiNetwork("Telefon", ""));
      s.baseUrl = "https://rehber.example.org:8443";
      s.token = "0123456789abcdef0123456789abcdef";
      s.rootCaPem = System.getenv("REHBER_TEST_PEM");
      s.profile = 2; s.fallMode = 1; s.cloudConsent = 1; s.wrist = 1; s.speechRateWpm = 140; s.quiet = 0;
      s.userName = "Ayşe Gül";
      s.contacts = Arrays.asList("+905321112233", "+4915112345678");
    }
    byte[] blob = SetupBlob.build(s);
    for (byte[] f : SetupBlob.frames(blob, Integer.parseInt(a[1]))) {
      StringBuilder sb = new StringBuilder();
      for (byte b : f) sb.append(String.format("%02x", b & 0xff));
      System.out.println(sb);
    }
  }
}
'''

CPP_DRIVER = r'''
#include "firmware/poc/AgentLink.h"
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber::poc::agent;
static void str(const char* k, const char* v, bool comma = true) {
  std::printf("\"%s\":\"", k);
  for (const char* p = v; *p; ++p) {
    if (*p == '\n') { std::printf("\\n"); continue; }
    if (*p == '"' || *p == '\\') std::putchar('\\');
    std::putchar(*p);
  }
  std::printf("\"%s", comma ? "," : "");
}
int main() {
  static SetupAssembler a;
  static SetupData d;
  static StoredSettings s;
  std::string line;
  SetupStep last = SetupStep::Continue;
  while (std::getline(std::cin, line)) {
    std::vector<uint8_t> f;
    for (size_t i = 0; i + 1 < line.size(); i += 2) f.push_back(uint8_t(std::stoul(line.substr(i, 2), nullptr, 16)));
    last = a.feed(f.data(), f.size());
    if (last == SetupStep::Error) { std::printf("{\"error\":%d}\n", int(a.error())); return 0; }
  }
  if (last != SetupStep::Ready) { std::printf("{\"error\":\"not_ready\"}\n"); return 0; }
  const SetupCode c = parseSetupBlob(a.blob(), a.size(), d);
  if (c != SetupCode::Ok) { std::printf("{\"error\":\"parse_%d\"}\n", int(c)); return 0; }
  std::strcpy(s.name, "eski");
  mergeSetup(s, d);
  std::printf("{\"present\":%u,\"wifi\":[", unsigned(d.present));
  for (unsigned i = 0; i < s.wifiCount; ++i) {
    std::printf("%s{", i ? "," : "");
    str("ssid", s.wifi[i].ssid); str("pass", s.wifi[i].pass, false);
    std::printf("}");
  }
  std::printf("],");
  str("url", s.url); str("token", s.token); str("ca", s.ca); str("name", s.name);
  std::printf("\"profile\":%u,\"fall\":%u,\"cloud\":%u,\"wrist\":%u,\"rate\":%u,\"quiet\":%u,\"configured\":%d,\"contacts\":[",
              s.profile, s.fallMode, s.cloud, s.wrist, unsigned(s.rateWpm), s.quiet, serverConfigured(s) ? 1 : 0);
  for (unsigned i = 0; i < s.contactCount; ++i) std::printf("%s\"%s\"", i ? "," : "", s.contacts[i]);
  std::printf("]}\n");
  return 0;
}
'''


def _javac():
    for cand in (JDK_BIN / 'javac', shutil.which('javac')):
        if cand and os.path.isfile(str(cand)) and os.access(str(cand), os.X_OK):
            return pathlib.Path(cand)
    return None


@unittest.skipUnless(_javac() and shutil.which('g++'), 'javac and g++ are needed')
class SetupInteropTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='rehber-setup-interop-')
        tmp = pathlib.Path(cls.tmp.name)
        javac = _javac()
        cls.java = javac.with_name('java')
        (tmp / 'Driver.java').write_text(JAVA_DRIVER, encoding='utf-8')
        classes = tmp / 'classes'
        subprocess.run([str(javac), '-encoding', 'UTF-8', '-d', str(classes), str(SETUP_BLOB), str(tmp / 'Driver.java')],
                       check=True, capture_output=True)
        cls.classes = classes
        (tmp / 'decode.cpp').write_text(CPP_DRIVER, encoding='utf-8')
        cls.decoder = tmp / 'decode'
        subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', f'-I{ROOT}', str(tmp / 'decode.cpp'),
                        '-o', str(cls.decoder)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _roundtrip(self, mode, payload):
        env = dict(os.environ, REHBER_TEST_PEM=PEM)
        frames = subprocess.run([str(self.java), '-cp', str(self.classes), 'Driver', mode, str(payload)], check=True,
                                capture_output=True, text=True, env=env).stdout
        lines = frames.split()
        self.assertEqual(lines[0][:2], '01')
        self.assertEqual(lines[-1], '03')
        self.assertTrue(all(len(bytes.fromhex(f)) <= payload + 3 for f in lines[1:-1]))
        out = subprocess.run([str(self.decoder)], input=frames, check=True, capture_output=True, text=True).stdout
        return json.loads(out), len(lines)

    def test_full_setup_both_mtus(self):
        for payload in (17, 240):
            with self.subTest(payload=payload):
                got, nframes = self._roundtrip('full', payload)
                self.assertNotIn('error', got)
                self.assertEqual(got['wifi'], [{'ssid': 'Ev Ağı', 'pass': 'parola123'}, {'ssid': 'Telefon', 'pass': ''}])
                self.assertEqual(got['url'], 'https://rehber.example.org:8443')
                self.assertEqual(got['token'], '0123456789abcdef0123456789abcdef')
                self.assertIn('-----BEGIN CERTIFICATE-----', got['ca'])
                self.assertEqual((got['profile'], got['fall'], got['cloud'], got['wrist'], got['rate'], got['quiet']),
                                 (2, 1, 1, 1, 140, 0))
                self.assertEqual(got['name'], 'Ayşe Gül')
                self.assertEqual(got['contacts'], ['+905321112233', '+4915112345678'])
                self.assertEqual(got['configured'], 1)
                if payload == 17:
                    self.assertGreater(nframes, 20)   # default MTU: many small writes

    def test_factory_reset_alone(self):
        got, _ = self._roundtrip('reset', 17)
        self.assertNotIn('error', got)
        self.assertEqual(got['profile'], 3)
        self.assertEqual(got['name'], '')            # the reset cleared the old name
        self.assertEqual(got['wifi'], [])
        self.assertEqual(got['configured'], 0)


if __name__ == '__main__':
    unittest.main()

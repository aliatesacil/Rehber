#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x .tools/kicad/usr/bin/kicad-cli ]]; then source scripts/env.sh; fi
mkdir -p release/reports
if command -v kicad-cli >/dev/null 2>&1; then
 # Raporlar release/reports altına yazılır: hardware/v02 içindekiler 1 Ekim 2026'nın KiCad 9 kaydıdır, denetim onları değiştirmez.
 for board_dir in hardware/v02 hardware/v02/gnss; do
  report_dir="release/reports/kicad/$board_dir"
  mkdir -p "$report_dir"
  kicad-cli sch erc "$board_dir/rehber.kicad_sch" --exit-code-violations -o "$report_dir/erc.txt"
  kicad-cli pcb drc "$board_dir/rehber.kicad_pcb" --exit-code-violations -o "$report_dir/drc.txt"
  kicad-cli sch export netlist --format kicadxml "$board_dir/rehber.kicad_sch" -o "$report_dir/rehber.net.xml"
 done
 python3 scripts/hardware/verify_netlist.py --net release/reports/kicad/hardware/v02/rehber.net.xml
 python3 scripts/hardware/verify_netlist.py --gnss --net release/reports/kicad/hardware/v02/gnss/rehber.net.xml
else
 echo "UYARI: kicad-cli bulunamadı; ERC/DRC/netlist kontrolleri atlandı."
fi
python3 tests/app/route_upload_test.py
python3 tests/app/prepare_ocr_ca_test.py
TEST_DIR="$(mktemp -d /tmp/rehber-tests.XXXXXX)"
trap 'rm -rf "$TEST_DIR"' EXIT
for name in firmware gnss firmware_integration; do
 g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -Itests/stubs/generic "tests/integration/${name}_test.cpp" -o "$TEST_DIR/$name"
 "$TEST_DIR/$name" /tmp/rehber-test-route.bin
done
# Yavaş Python grupları run_parallel.py ile dosya dosya, aynı anda koşar (27 Aralık 2026): aynı testler, daha kısa süre.
# OCR/yapay zekâ servisi (Pillow gerekir; proje sanal ortamı varsa onu kullan).
# Varsayılan model katmanları yerel Gemma'dır (Ollama). Testler gerçek modele hiç gitmesin: katmanlar kapalı,
# model isteyen testler kendi sahte nesnelerini kurar.
export REHBER_SCENE_ENABLED=0 REHBER_AGENT_LLM=0 REHBER_GLASS_VLM=0
SERVICE_PY=python3
if [[ -x .tools/placement-python/bin/python ]]; then SERVICE_PY=.tools/placement-python/bin/python; fi
"$SERVICE_PY" scripts/tests/run_parallel.py -W error tests/service/service_test.py tests/service/scene_test.py tests/service/framing_test.py tests/service/agent_test.py tests/service/dialogue_test.py tests/service/reminder_test.py tests/service/sos_test.py tests/service/agent_device_interop_test.py tests/service/glass_test.py tests/service/sound_agent_test.py tests/service/voice_recording_kit_test.py tests/service/setup_qr_test.py tests/service/tr_speech_test.py tests/service/voice_master_test.py tests/service/gs1_test.py tests/service/offline_check_test.py tests/service/deploy_config_test.py tests/service/device_tokens_test.py tests/service/state_store_test.py tests/service/ollama_provider_test.py tests/service/quota_metrics_test.py tests/service/product_db_test.py tests/service/gemma_tiers_test.py tests/service/live_agent_test.py tests/service/menu_test.py tests/service/second_look_test.py tests/service/cut_frame_test.py tests/service/asked_test.py tests/service/connectors_test.py tests/service/memory_test.py tests/service/agent_memory_test.py tests/service/assistant_tools_test.py tests/service/manage_test.py tests/service/dual_reader_test.py tests/service/agent_quality_test.py tests/service/agent_wiring_test.py \
 tests/service/agent_accuracy_test.py tests/service/android_text_parity_test.py tests/service/line_reader_test.py tests/service/local_vlm_test.py tests/service/stt_test.py tests/service/tr_facts_test.py tests/service/tts_test.py tests/service/whole_number_test.py tests/service/agent_withhold_test.py tests/service/agent_emergency_test.py tests/service/red_team_labels_test.py tests/service/red_team_flow_test.py tests/service/red_team_third_test.py tests/service/arm_recordings_test.py tests/service/internet_access_test.py tests/service/alarms_test.py tests/service/alarm_agent_test.py tests/service/shop_order_test.py tests/service/firmware_update_test.py tests/service/token_guard_test.py tests/service/shop_wiring_test.py tests/service/pulse_locate_test.py tests/service/walk_route_test.py tests/service/practice_test.py
# TÜBİTAK 2204-A deney analizleri, Deney A yürütücüsü ve Deney E deneme listesi (sentetik test verisiyle).
"$SERVICE_PY" scripts/tests/run_parallel.py tests/tubitak/test_yz_kullanim.py tests/tubitak/test_deney_d_sunucu.py tests/tubitak/test_deney_analiz.py tests/tubitak/test_deney_a_calistir.py tests/tubitak/test_deney_a_araclar.py tests/tubitak/test_deney_a_punto.py tests/tubitak/test_deney_e_liste.py tests/tubitak/test_deney_b_gunluk.py tests/tubitak/test_rapor_denetle.py tests/tubitak/test_olcumsuz_rapor.py
# Rapor ve ek belge üreticileri python-docx ister (.tools/report-python); yoksa atlanır.
if [[ -x .tools/report-python/bin/python ]]; then
 .tools/report-python/bin/python scripts/tests/run_parallel.py tests/tubitak/test_rapor_docx.py tests/tubitak/test_ek_belgeler.py tests/tubitak/test_olcumsuz_rapor.py
else
 echo "UYARI: .tools/report-python yok; rapor üretici testleri atlandı."
fi
# Giyim konforu: kayıtlı wear-comfort.json hesapla birebir aynı mı (≈45 sn; dosya yazmaz) + sıralama/SCAD kahini (≈20 sn).
"$SERVICE_PY" -W error scripts/mechanical/wear_comfort_check.py --check
"$SERVICE_PY" -W error tests/placement/wear_comfort_oracle.py
# Deney C baskı dosyaları ve v84 konfor maketleri: kütle, biçim ve belgeler bugünkü gövde ve modelle aynı mı (OpenSCAD gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/deney_c_parts_test.py
# 1. prototipin kamera kapağı: kayıt bugünkü çizim ve kasayla aynı mı, mercek üç açıda da örtülü mü (OpenSCAD gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/kamera_kapagi_test.py
# IP (IEC 60529) hesabı: kayıtlı ip-estimate.json ölçülerden yeniden hesaplanınca aynı mı + fizik/hane denetimi (OpenSCAD gerekmez).
"$SERVICE_PY" -W error scripts/mechanical/ip_estimate.py --check
"$SERVICE_PY" -W error -m unittest tests/placement/ip_estimate_test.py
# Final ürün (v84, Rev A) elektronik bütçesi ve ESP32-S3 bacak haritası: kayıtlı sonuç hesapla aynı mı (KiCad/OpenSCAD gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/v84_electronics_budget_test.py tests/placement/v84_pinmap_test.py tests/placement/v84_power_rules_test.py tests/placement/v84_camera_flex_test.py
# Hazır modüllü saat: tek saatin bedeli 15.000 TL'nin altında mı, parçalar sığıyor mu, her su yolu kapalı mı, istasyona tuşa basmadan oturuyor mu, kasa bugünkü dizmeden mi çizildi, küçük devrenin her ucu bağlı ve listede mi (hesap; ağ ve OpenSCAD gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/v13_module_cost_test.py tests/placement/v13_module_fit_test.py tests/placement/v13_water_test.py tests/placement/v13_plate_test.py tests/placement/v13_heat_test.py tests/placement/v13_station_test.py tests/placement/v13_look_test.py tests/placement/v13_case_test.py tests/placement/v13_side_motor_test.py tests/placement/v13_circuit_test.py
# v14 anakart: kayıtlar bugünkü karta mı ait, bacaklar, kasada yer, pil süresi, bedel (KiCad gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/v14_board_test.py tests/placement/v14_pins_test.py tests/placement/v14_fit_test.py tests/placement/v14_case_test.py tests/placement/v14_release_test.py tests/placement/v14_standard_test.py tests/placement/v14_power_test.py tests/placement/v14_cost_test.py tests/placement/v14_ekonomik_test.py
# Rev A yerleşim ve iz denemesi: kayıtlı kart şemayla aynı mı, bütün hatlar bağlı mı, ölçümler kayda uyuyor mu (KiCad gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/v84_rev_a_board_test.py
"$SERVICE_PY" -W error -m unittest tests/placement/v84_rev_a_body_test.py
# Şarj pedi uçlarının düz kesimi (gövde denemesi): kayıt bugünkü çizime ve yerleşime mi ait, yedi bedende çakışma yok mu (OpenSCAD gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/v84_pad_tips_test.py
# Kartı gövdede tutan kanca, dayanak ve baskılar (gövde denemesi): denge, sapma, montaj; kayıt bugünkü çizime ve yerleşime mi ait (OpenSCAD gerekmez).
"$SERVICE_PY" -W error -m unittest tests/placement/v84_board_holder_test.py
"$SERVICE_PY" -W error -m unittest tests/placement/v84_antenna_room_test.py
python3 -W error -m unittest tests/poc/prompt_clips_test.py tests/poc/setup_interop_test.py tests/poc/prompt_pack_board_check_test.py tests/poc/iram_budget_test.py tests/poc/camera_orientation_test.py tests/poc/firmware_wiring_test.py
# Bileklik yazılımı dört kart için derlenir, bölüme ve IRAM'e sığdığı denetlenir (karta yazmaz). ESP32 çekirdeği yoksa atlanır.
bash scripts/firmware/build_poc.sh || { [[ $? == 3 ]] && echo "atlandı: ESP32 çekirdeği kurulu değil"; }
# Masa köprüleri: çok eksenli kamera, USB kablosuyla okuma ve yüz tanıma (sahte cihaz/sunucu; yerel Tesseract/OpenCV varsa uçtan uca).
# Skydive karşılıkları (canlı bakış, panel rehberi, bilgisayar denetimi, ayarlar): sahte Gemma/AT-SPI; canlı AT-SPI denemesi REHBER_DESK_LIVE=1 ile.
"$SERVICE_PY" scripts/tests/run_parallel.py -W error tests/poc/gimbal_bench_loop_test.py tests/poc/usb_read_bridge_test.py tests/poc/bridge_tools_test.py tests/poc/stt_turkish_test.py tests/poc/face_registry_test.py tests/poc/scene_look_test.py tests/poc/web_lookup_test.py tests/poc/photo_enhance_test.py tests/poc/wake_word_test.py \
 tests/poc/bridge_settings_test.py tests/poc/sunum_test.py tests/poc/live_look_test.py tests/poc/panel_guide_test.py tests/poc/desk_control_test.py tests/poc/bridge_skydive_test.py \
 tests/poc/bridge_memory_test.py tests/poc/bridge_page_test.py tests/poc/frame_sharpness_test.py tests/service/desk_alarm_test.py tests/media/sound_synth_test.py tests/poc/number_voice_test.py
python3 scripts/hardware/check_poc_voice_fit.py
# Köprü sayfası ve jüri ekranı gerçek başsız Firefox'ta (≈65 + 30 sn; Firefox yoksa atlanır) ve eşya etiketleri: yerel OpenCV ister.
if [[ -x .tools/placement-python/bin/python ]]; then
 .tools/placement-python/bin/python -m unittest tests/poc/bridge_page_browser_test.py
 .tools/placement-python/bin/python -m unittest tests/poc/sunum_browser_test.py
 .tools/placement-python/bin/python -W error -m unittest tests/service/thing_labels_test.py
fi
# Phone-free end to end (real server + Whisper + PocRuntime, no hardware). Needs the local tools in
# scripts/tests/e2e_telefonsuz.py (~0.5 GB model); opt in with REHBER_E2E=1.
if [[ "${REHBER_E2E:-0}" == "1" ]]; then
 .tools/agent-e2e/bin/python scripts/tests/e2e_telefonsuz.py
fi
# Yardımcı firmware yığını (host, ASan/UBSan). Hedefe özel stub isteyen testler kendi scriptlerindedir.
# Dördü aynı anda derlenir ve koşar; biri kalırsa adı ve çıktısı yazılır, denetim durur.
run_cpp_test() {
 local name; name="$(basename "$1" .cpp)"
 if g++ -std=c++17 -pthread -Wall -Wextra -Werror -fsanitize=address,undefined -I. "$1" -o "$TEST_DIR/$name" 2> "$TEST_DIR/$name.err" &&
    ASAN_OPTIONS=detect_leaks=0 "$TEST_DIR/$name" > "$TEST_DIR/$name.log" 2>> "$TEST_DIR/$name.err"; then
  echo "geçti: $name"
 else
  echo "KALDI: $name"; tail -n 40 "$TEST_DIR/$name.err" "$TEST_DIR/$name.log" 2>/dev/null; return 1
 fi
}
export -f run_cpp_test; export TEST_DIR
printf '%s\0' \
 tests/media/tacton_perception_test.cpp tests/media/obstacle_ranger_test.cpp tests/media/obstacle_ranger_floor_cone_test.cpp \
 tests/media/obstacle_ranger_ttc_test.cpp tests/poc/poc_runtime_test.cpp tests/poc/agent_link_test.cpp tests/poc/link_check_test.cpp tests/poc/alarm_clock_test.cpp tests/poc/factory_wipe_test.cpp tests/poc/bluetooth_start_test.cpp tests/poc/rest_sleep_test.cpp tests/poc/firmware_update_test.cpp \
 tests/poc/prompt_pack_test.cpp tests/poc/poc_power_test.cpp tests/poc/poc_soak_test.cpp tests/poc/xiao_s3_board_test.cpp tests/poc/ana_kart14_test.cpp tests/poc/gnss_receiver_test.cpp tests/poc/locate_flow_test.cpp tests/poc/walk_guide_test.cpp tests/poc/nav_flow_test.cpp tests/poc/practice_flow_test.cpp tests/poc/pulse_flow_test.cpp tests/poc/max30102_wear_test.cpp tests/poc/nmea_gga_test.cpp tests/poc/cell_gauge_test.cpp tests/poc/charge_watch_test.cpp tests/poc/closed_case_test.cpp \
 tests/poc/poc_drum_keys_test.cpp tests/poc/poc_espcam_test.cpp tests/poc/assembly_check_test.cpp tests/poc/usb_bench_control_test.cpp tests/poc/sensor_gain_test.cpp \
 tests/media/blind_ux_and_tacton_test.cpp \
 tests/media/comfort_stack_test.cpp tests/media/daily_assist_test.cpp tests/media/all_ages_assist_integration_test.cpp \
 tests/media/charge_feedback_test.cpp tests/media/single_erm_haptic_test.cpp tests/media/fast_read_pipeline_test.cpp \
 tests/media/multimodal_runtime_test.cpp tests/media/sound_alert_detector_test.cpp \
 tests/media/taptic_direction_test.cpp tests/media/attitude_pointer_test.cpp tests/media/gimbal_aim_test.cpp \
 tests/media/sound_code_test.cpp tests/media/rev_a_power_test.cpp tests/media/arm_gesture_test.cpp tests/media/speech_end_test.cpp \
 tests/media/sound_recognizer_test.cpp tests/media/sound_classifier_int8_test.cpp tests/media/wake_word_net_test.cpp tests/media/audio_front_end_test.cpp \
 tests/poc/frame_sharpness_test.cpp tests/poc/kamera_preflight_test.cpp tests/poc/shutter_gate_test.cpp \
 tests/media/audio_preview_v10_test.cpp tests/media/audio_profile_v11_test.cpp tests/media/audio_speech_v10_test.cpp \
 tests/media/bridge_power_guard_test.cpp tests/media/camera_byte_link_test.cpp tests/media/camera_capture_session_test.cpp \
 tests/media/camera_lid_test.cpp tests/media/camera_power_v10_test.cpp tests/media/camera_sender_test.cpp \
 tests/media/camera_session_test.cpp tests/media/camera_transfer_test.cpp tests/media/capture_identity_test.cpp \
 tests/media/drum_motion_test.cpp tests/media/erm_tone_test.cpp tests/media/haptic_cues_v10_test.cpp \
 tests/media/host_frame_store_test.cpp tests/media/load_arbiter_test.cpp tests/media/mp3_speech_v10_test.cpp \
 tests/media/ppg_vitals_test.cpp tests/media/pulse_gate_test.cpp tests/media/pulse_meter_test.cpp tests/media/read_aim_v10_test.cpp tests/media/read_session_v10_test.cpp \
 tests/media/read_voice_v10_test.cpp tests/media/slider_calibration_test.cpp tests/media/wrist_vital_gate_test.cpp |
 xargs -0 -n 1 -P 4 bash -c 'run_cpp_test "$1"' _
# Gradle JAVA_HOME'u scripts/env.sh'tan alır; yerel araç zinciri yoksa sistem Java'sı kullanılır.
if [[ -d .tools/java ]]; then
 (source scripts/env.sh && cd apps/android && ./gradlew testDebugUnitTest lintDebug assembleDebug)
else
 (cd apps/android && ./gradlew testDebugUnitTest lintDebug assembleDebug)
fi

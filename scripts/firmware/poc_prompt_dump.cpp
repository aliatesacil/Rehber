// Prints every sentence the PoC wristband can say on its own (firmware/poc/PocRuntime.h, Prompt),
// one JSON object per line: {"n": <clip number>, "tone": "<info|ok|warn|alarm>", "text": "..."}.
// scripts/firmware/poc_prompt_clips.py turns them into the LittleFS clip pack "/prompts.rpk" that
// PocAudio plays; without the clips the wristband can only beep the prompt's tone.
#include "../../firmware/poc/PocRuntime.h"
#include <cstdio>

int main() {
  using rehber::poc::Prompt;
  using rehber::poc::PromptTone;
  static const char* const kTone[] = {"info", "ok", "warn", "alarm"};
  for (unsigned i = 1; i < unsigned(Prompt::Count); ++i) {
    const Prompt p = Prompt(i);
    std::printf("{\"n\": %u, \"tone\": \"%s\", \"text\": \"", i, kTone[unsigned(rehber::poc::promptTone(p)) & 3u]);
    for (const char* c = rehber::poc::promptText(p); *c; ++c) {
      if (*c == '"' || *c == '\\') std::putchar('\\');
      std::putchar(*c);
    }
    std::printf("\"}\n");
  }
  return 0;
}

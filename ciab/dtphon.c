/* DECtalk to memory: speaks stdin, writes 16-bit 11025 Hz mono PCM to argv[1], and prints one line per phoneme as
   the synthesizer reports it: code (font*256 + index), sample number where it starts, duration field.
   Build:  D=~/Models/dectalk-src/dectalk/dist; clang -I$D/include -o dtphon dtphon.c -L$D/lib -ltts -Wl,-rpath,$D/lib
   Run with the current directory = $D (it reads DECtalk.conf and the dictionaries there). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <dtk/dtmmedefs.h>
#include <dtk/ttsapi.h>
static void cb(LONG a, LONG b, DWORD c, UINT d) {}
int main(int argc, char **argv) {
    LPTTS_HANDLE_T h = NULL;
    static char text[200000];
    size_t n = fread(text, 1, sizeof text - 1, stdin); text[n] = 0;
    if (TextToSpeechStartup(&h, WAVE_MAPPER, DO_NOT_USE_AUDIO_DEVICE, cb, 0) != MMSYSERR_NOERROR) { fprintf(stderr, "startup failed\n"); return 1; }
    TTS_BUFFER_T b; memset(&b, 0, sizeof b);
    b.dwMaximumBufferLength = 11025 * 2 * 120; b.lpData = malloc(b.dwMaximumBufferLength);
    b.dwMaximumNumberOfPhonemeChanges = 8000; b.lpPhonemeArray = calloc(8000, sizeof(TTS_PHONEME_T));
    b.dwMaximumNumberOfIndexMarks = 100; b.lpIndexArray = calloc(100, sizeof(TTS_INDEX_T));
    TextToSpeechSetSpeaker(h, 0);
    if (TextToSpeechOpenInMemory(h, WAVE_FORMAT_1M16) != MMSYSERR_NOERROR) { fprintf(stderr, "open in memory failed\n"); return 1; }
    TextToSpeechAddBuffer(h, &b);
    TextToSpeechSpeak(h, text, TTS_FORCE);
    /* TextToSpeechSync never returns here with one big buffer: poll until nothing is added for 0.4 s (3.5 s limit; paul.py tries again when nothing came) */
    unsigned last = 0, still = 0;
    for (int k = 0; k < 70 && still < 8; k++) {
        usleep(50000);
        if (b.dwBufferLength && b.dwBufferLength == last) still++; else still = 0;
        last = b.dwBufferLength;
    }
    FILE *f = fopen(argv[1], "wb"); fwrite(b.lpData, 1, b.dwBufferLength, f); fclose(f);
    printf("bytes %u\n", (unsigned)b.dwBufferLength);
    for (unsigned i = 0; i < b.dwNumberOfPhonemeChanges; i++)
        printf("%u %u %u\n", (unsigned)b.lpPhonemeArray[i].dwPhoneme, (unsigned)b.lpPhonemeArray[i].dwPhonemeSampleNumber, (unsigned)b.lpPhonemeArray[i].dwPhonemeDuration);
    fflush(stdout); _Exit(0);
}

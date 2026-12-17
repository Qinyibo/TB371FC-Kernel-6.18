// SPDX-License-Identifier: Apache-2.0
// AAudio speaker-to-mic test. No input samples leave the process.
#include <aaudio/AAudio.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { rate = 48000, chunk = 480, blocks = 400 };
static const int64_t timeout_ns = 2000000000;
static void check(const char *op, int result, int expected) {
    if (result != expected) {
        fprintf(stderr, "%s: %d (%s), expected %d\n", op, result,
                AAudio_convertResultToText(result), expected);
        exit(1);
    }
}
static AAudioStream *open_stream(aaudio_direction_t dir) {
    AAudioStreamBuilder *builder;
    AAudioStream *s;
    check("builder", AAudio_createStreamBuilder(&builder), AAUDIO_OK);
    AAudioStreamBuilder_setDirection(builder, dir);
    AAudioStreamBuilder_setPackageName(builder, "com.android.shell");
    AAudioStreamBuilder_setSampleRate(builder, rate);
    AAudioStreamBuilder_setFormat(builder, AAUDIO_FORMAT_PCM_I16);
    AAudioStreamBuilder_setChannelCount(builder, dir == AAUDIO_DIRECTION_OUTPUT ? 2 : 1);
    if (dir == AAUDIO_DIRECTION_INPUT)
        AAudioStreamBuilder_setInputPreset(builder, AAUDIO_INPUT_PRESET_CAMCORDER);
    else
        AAudioStreamBuilder_setUsage(builder, AAUDIO_USAGE_MEDIA);
    check("open", AAudioStreamBuilder_openStream(builder, &s), AAUDIO_OK);
    check("destroy", AAudioStreamBuilder_delete(builder), AAUDIO_OK);
    check("start", AAudioStream_requestStart(s), AAUDIO_OK);
    printf("direction=%d device=%d\n", dir, AAudioStream_getDeviceId(s));
    return s;
}
static double power_at(const int16_t *x, int hz) {
    double re = 0, im = 0;
    for (int i = 0; i < chunk; ++i) {
        double a = 2*M_PI*i*hz/rate;
        re += x[i]*cos(a);
        im += x[i]*sin(a);
    }
    return re*re + im*im;
}
int main(void) {
    AAudioStream *out = open_stream(AAUDIO_DIRECTION_OUTPUT);
    AAudioStream *in = open_stream(AAUDIO_DIRECTION_INPUT);
    int16_t tx[chunk*2], rx[chunk];
    double energy[2][2] = {{0}};
    const int hz[] = {900, 1400};
    for (int n = 0; n < blocks; n++) {
        int segment = n / (blocks/2);
        for (int i = 0; i < chunk; ++i)
            tx[2*i] = tx[2*i+1] = (int16_t)(900*sin(2*M_PI*i*hz[segment]/rate));
        check("write", AAudioStream_write(out,tx,chunk,timeout_ns),chunk);
        check("read", AAudioStream_read(in,rx,chunk,timeout_ns),chunk);
        if (n % (blocks/2) >= 60)
            for (int b = 0; b < 2; ++b) energy[segment][b] += power_at(rx,hz[b]);
    }
    check("input close", AAudioStream_close(in), AAUDIO_OK);
    check("output close", AAudioStream_close(out), AAUDIO_OK);
    int fail = 0;
    for (int i = 0; i < 2; ++i) {
        double db = 10*log10((energy[i][i]+1)/(energy[i][1-i]+1));
        printf("%d Hz contrast %.1f dB\n",hz[i],db);
        if (db < 10) fail = 1;
    }
    return fail;
}

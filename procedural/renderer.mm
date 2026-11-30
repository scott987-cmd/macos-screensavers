// Offscreen Metal renderer. Meshes and sampled camera/group transforms come from geometry.py.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

static void fail(NSString *message) {
    fprintf(stderr, "%s\n", message.UTF8String);
    exit(1);
}
static NSData *readFile(NSString *path) {
    NSData *d = [NSData dataWithContentsOfFile:path];
    if (!d)
        fail([@"Cannot read " stringByAppendingString:path]);
    return d;
}
int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc != 9)
            fail(@"renderer SHADER DATA WIDTH HEIGHT FRAMES GROUPS SCENE OUTPUT.bgra|-");
        NSString *dir = @(argv[2]);
        int w = atoi(argv[3]), h = atoi(argv[4]), frames = atoi(argv[5]), groups = atoi(argv[6]),
            scene = atoi(argv[7]);
        id<MTLDevice> gpu = MTLCreateSystemDefaultDevice();
        if (!gpu)
            fail(@"Metal device unavailable");
        NSError *error = nil;
        NSString *source = [[NSString alloc] initWithData:readFile(@(argv[1])) encoding:NSUTF8StringEncoding];
        id<MTLLibrary> library = [gpu newLibraryWithSource:source options:nil error:&error];
        if (!library)
            fail(error.localizedDescription);
        auto pipeline = [&](NSString *vertex, NSString *fragment, MTLPixelFormat color, MTLPixelFormat depth,
                            int samples) {
            MTLRenderPipelineDescriptor *p = [MTLRenderPipelineDescriptor new];
            p.vertexFunction = [library newFunctionWithName:vertex];
            if (fragment)
                p.fragmentFunction = [library newFunctionWithName:fragment];
            p.colorAttachments[0].pixelFormat = color;
            p.depthAttachmentPixelFormat = depth;
            p.rasterSampleCount = samples;
            id<MTLRenderPipelineState> state = [gpu newRenderPipelineStateWithDescriptor:p error:&error];
            if (!state)
                fail(error.localizedDescription);
            return state;
        };
        auto texture = [&](int width, int height, MTLPixelFormat fmt, NSUInteger samples,
                           MTLTextureUsage use) {
            MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt
                                                                                         width:width
                                                                                        height:height
                                                                                     mipmapped:NO];
            d.usage = use;
            d.storageMode = MTLStorageModePrivate;
            if (samples > 1) {
                d.textureType = MTLTextureType2DMultisample;
                d.sampleCount = samples;
            }
            id<MTLTexture> t = [gpu newTextureWithDescriptor:d];
            if (!t)
                fail(@"Texture allocation failed");
            return t;
        };
        auto loadBuffer = [&](NSString *file) {
            NSData *d = readFile([dir stringByAppendingPathComponent:file]);
            return [gpu newBufferWithBytes:d.bytes length:d.length options:MTLResourceStorageModeShared];
        };
        auto vertices = loadBuffer(@"vertices");
        auto indices = loadBuffer(@"indices");
        NSData *timeline = readFile([dir stringByAppendingPathComponent:@"frames"]);
        size_t stride = 160 + 64 * groups;
        if (timeline.length != stride * frames)
            fail(@"Invalid timeline");
        const auto hdr = MTLPixelFormatRGBA16Float, zfmt = MTLPixelFormatDepth32Float,
                   finalfmt = MTLPixelFormatBGRA8Unorm;
        const auto rw = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
        int aa = [gpu supportsTextureSampleCount:4] ? 4 : 1;
        auto shadow = texture(2048, 2048, zfmt, 1, rw),
             depth = texture(w, h, zfmt, aa, MTLTextureUsageRenderTarget), color = texture(w, h, hdr, 1, rw);
        auto msaa = aa > 1 ? texture(w, h, hdr, aa, MTLTextureUsageRenderTarget) : color;
        auto mirror = texture(scene == 2 ? w : 1, scene == 2 ? h : 1, hdr, 1, rw);
        auto dummy = texture(1, 1, hdr, 1, rw);
        auto target = texture(w, h, finalfmt, 1, MTLTextureUsageRenderTarget);
        auto shadowPipe = pipeline(@"shadowVertex", nil, MTLPixelFormatInvalid, zfmt, 1);
        auto skyPipe = pipeline(@"screenVertex", @"skyFragment", hdr, zfmt, aa);
        auto geomPipe = pipeline(@"meshVertex", @"surface", hdr, zfmt, aa);
        auto finalPipe = pipeline(@"screenVertex", @"grade", finalfmt, MTLPixelFormatInvalid, 1);
        MTLDepthStencilDescriptor *zd = [MTLDepthStencilDescriptor new];
        zd.depthCompareFunction = MTLCompareFunctionLess;
        zd.depthWriteEnabled = YES;
        auto zstate = [gpu newDepthStencilStateWithDescriptor:zd];
        MTLDepthStencilDescriptor *empty = [MTLDepthStencilDescriptor new];
        auto noDepth = [gpu newDepthStencilStateWithDescriptor:empty];
        id<MTLCommandQueue> queue = [gpu newCommandQueue];
        NSUInteger pitch = ((w * 4 + 255) / 256) * 256;
        auto readback = [gpu newBufferWithLength:pitch * h options:MTLResourceStorageModeShared];
        auto models = [gpu newBufferWithLength:64 * groups options:MTLResourceStorageModeShared];
        FILE *out = !strcmp(argv[8], "-") ? stdout : fopen(argv[8], "wb");
        if (!out)
            fail(@"Cannot write frame stream");
        for (int i = 0; i < frames; i++)
            @autoreleasepool {
                const uint8_t *p = (const uint8_t *)timeline.bytes + i * stride;
                memcpy(models.contents, p + 160, 64 * groups);
                auto cb = [queue commandBuffer];
                auto draw = [&](id<MTLRenderCommandEncoder> e, const void *camera) {
                    [e setVertexBuffer:vertices offset:0 atIndex:0];
                    [e setVertexBytes:camera length:160 atIndex:1];
                    [e setVertexBuffer:models offset:0 atIndex:2];
                    [e drawIndexedPrimitives:MTLPrimitiveTypeTriangle
                                  indexCount:indices.length / 4
                                   indexType:MTLIndexTypeUInt32
                                 indexBuffer:indices
                           indexBufferOffset:0];
                };
                MTLRenderPassDescriptor *s = [MTLRenderPassDescriptor renderPassDescriptor];
                s.depthAttachment.texture = shadow;
                s.depthAttachment.loadAction = MTLLoadActionClear;
                s.depthAttachment.clearDepth = 1;
                s.depthAttachment.storeAction = MTLStoreActionStore;
                auto e = [cb renderCommandEncoderWithDescriptor:s];
                [e setRenderPipelineState:shadowPipe];
                [e setDepthStencilState:zstate];
                draw(e, p);
                [e endEncoding];
                auto beauty = [&](id<MTLTexture> dest, bool mirrored) {
                    float f[40];
                    memcpy(f, p, 160);
                    f[37] = mirrored ? 1 : 0;
                    if (mirrored)
                        for (int k = 0; k < 4; k++)
                            f[k * 4 + 2] *= -1;
                    auto pass = [MTLRenderPassDescriptor renderPassDescriptor];
                    auto a = pass.colorAttachments[0];
                    a.texture = aa > 1 ? msaa : dest;
                    a.loadAction = MTLLoadActionDontCare;
                    a.storeAction = aa > 1 ? MTLStoreActionMultisampleResolve : MTLStoreActionStore;
                    if (aa > 1)
                        a.resolveTexture = dest;
                    pass.depthAttachment.texture = depth;
                    pass.depthAttachment.loadAction = MTLLoadActionClear;
                    pass.depthAttachment.clearDepth = 1;
                    pass.depthAttachment.storeAction = MTLStoreActionDontCare;
                    auto enc = [cb renderCommandEncoderWithDescriptor:pass];
                    [enc setDepthStencilState:noDepth];
                    [enc setRenderPipelineState:skyPipe];
                    [enc setFragmentBytes:f length:160 atIndex:1];
                    [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
                    [enc setDepthStencilState:zstate];
                    [enc setRenderPipelineState:geomPipe];
                    [enc setFragmentTexture:shadow atIndex:0];
                    [enc setFragmentTexture:mirrored ? dummy : mirror atIndex:1];
                    draw(enc, f);
                    [enc endEncoding];
                };
                if (scene == 2)
                    beauty(mirror, true);
                beauty(color, false);
                auto pass = [MTLRenderPassDescriptor renderPassDescriptor];
                pass.colorAttachments[0].texture = target;
                pass.colorAttachments[0].loadAction = MTLLoadActionDontCare;
                pass.colorAttachments[0].storeAction = MTLStoreActionStore;
                auto post = [cb renderCommandEncoderWithDescriptor:pass];
                [post setRenderPipelineState:finalPipe];
                [post setFragmentTexture:color atIndex:0];
                [post setFragmentBytes:p length:160 atIndex:1];
                [post drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
                [post endEncoding];
                auto blit = [cb blitCommandEncoder];
                [blit copyFromTexture:target
                                 sourceSlice:0
                                 sourceLevel:0
                                sourceOrigin:MTLOriginMake(0, 0, 0)
                                  sourceSize:MTLSizeMake(w, h, 1)
                                    toBuffer:readback
                           destinationOffset:0
                      destinationBytesPerRow:pitch
                    destinationBytesPerImage:pitch * h];
                [blit endEncoding];
                [cb commit];
                [cb waitUntilCompleted];
                if (cb.status == MTLCommandBufferStatusError)
                    fail(cb.error.localizedDescription);
                if (pitch == w * 4) {
                    if (fwrite(readback.contents, pitch * h, 1, out) != 1)
                        return 2;
                } else
                    for (int y = 0; y < h; y++)
                        if (fwrite((uint8_t *)readback.contents + y * pitch, w * 4, 1, out) != 1)
                            return 2;
                if ((i + 1) % 96 == 0)
                    fprintf(stderr, "%d/%d frames\n", i + 1, frames);
            }
        return fclose(out) == 0 ? 0 : 1;
    }
}

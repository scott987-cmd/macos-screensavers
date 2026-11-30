#import <ScreenSaver/ScreenSaver.h>
#import <AVFoundation/AVFoundation.h>
#import <QuartzCore/QuartzCore.h>

@interface SAVER_VIEW_CLASS : ScreenSaverView
@end

@implementation SAVER_VIEW_CLASS {
    AVQueuePlayer *_queue;
    AVPlayerLooper *_looper;
    AVPlayerLayer *_video;
}
- (instancetype)initWithFrame:(NSRect)frame isPreview:(BOOL)preview {
    self = [super initWithFrame:frame isPreview:preview];
    if (self) {
        self.wantsLayer = YES;
        self.layer.backgroundColor = NSColor.blackColor.CGColor;
        NSURL *poster = [[NSBundle bundleForClass:self.class] URLForResource:@"Poster" withExtension:@"jpg"];
        if (poster) {
            NSImage *image = [[NSImage alloc] initWithContentsOfURL:poster];
            self.layer.contents = [image layerContentsForContentsScale:1.0];
            self.layer.contentsGravity = kCAGravityResizeAspectFill;
        }
        self.animationTimeInterval = 0.25;
    }
    return self;
}
- (void)startPlayback {
    if (_queue) return;
    NSURL *url = [[NSBundle bundleForClass:self.class] URLForResource:@"Flight" withExtension:@"mp4"];
    if (!url) return;
    _queue = [AVQueuePlayer queuePlayerWithItems:@[]];
    _queue.muted = YES;
    _queue.preventsDisplaySleepDuringVideoPlayback = NO;
    _looper = [AVPlayerLooper playerLooperWithPlayer:_queue templateItem:[AVPlayerItem playerItemWithURL:url]];
    _video = [AVPlayerLayer playerLayerWithPlayer:_queue];
    _video.videoGravity = AVLayerVideoGravityResizeAspectFill;
    _video.frame = self.bounds;
    _video.autoresizingMask = kCALayerWidthSizable | kCALayerHeightSizable;
    [self.layer addSublayer:_video];
    [_queue play];
}
- (void)startAnimation {
    [super startAnimation];
    [self startPlayback];
}
- (void)releasePlayback {
    [_queue pause];
    [_looper disableLooping];
    _video.player = nil;
    [_video removeFromSuperlayer];
    [_queue removeAllItems];
    _looper = nil;
    _video = nil;
    _queue = nil;
}
- (void)stopAnimation {
    [self releasePlayback];
    [super stopAnimation];
}
- (void)viewDidMoveToWindow {
    [super viewDidMoveToWindow];
    if (!self.window) [self releasePlayback];
    else if (self.isPreview) [self startPlayback];
}
- (void)animateOneFrame {
    // AVPlayerLayer schedules video presentation on its own media clock.
}
@end

// ============================================================================
//  PocketHarvest.m — 《晴空农场物语》(Pocket Harvest / 大空ヘクタール農園)
//  纯 Objective-C + SpriteKit 单文件原生 iOS 模拟经营游戏
//  无 HTML/JS/WebView、无图片资源，全部 UI 由代码绘制（圆角色块 + 圆形作物）
//
//  编译（arm64 真机二进制）:
//  clang -target arm64-apple-ios13.0 \
//    -isysroot /data/ios-build/sdks/iPhoneOS16.5.sdk \
//    -fobjc-arc -fuse-ld=lld -Wall \
//    -framework UIKit -framework SpriteKit -framework Foundation -framework CoreGraphics \
//    -o /tmp/ph_test /data/ios-build/native/PocketHarvest.m
// ============================================================================

#import <UIKit/UIKit.h>
#import <SpriteKit/SpriteKit.h>
#import <stdlib.h>

// ============================================================================
// 可调数值常量（集中管理）
// ============================================================================
enum {
    kPlotCols      = 4,                      // 田地列数
    kPlotRows      = 3,                      // 田地行数
    kPlotCount     = kPlotCols * kPlotRows,  // 田地总数 12
    kCropCount     = 4,                      // 作物种类
    kAnimalCount   = 3,                      // 动物种类（鸡/牛/羊）
    kFacilityCount = 4,                      // 观光设施种类
};

static const CGFloat    kDesignW = 400.0;             // 设计分辨率（宽）
static const CGFloat    kDesignH = 866.0;             // 设计分辨率（高）
static const CGFloat    kPlotW   = 84.0;              // 单块田宽
static const CGFloat    kPlotH   = 72.0;              // 单块田高
static const CGFloat    kPlotGapX = 10.0;             // 田块横向间距
static const CGFloat    kPlotGapY = 10.0;             // 田块纵向间距

static const NSInteger  kMaxQuality = 5;              // 品种改良最高等级
static const NSInteger  kStartMoney = 1000;           // 开局金钱
static const NSInteger  kMaxOrders = 3;               // 同时最多订单数
static const NSInteger  kOrderSpawnChance = 65;       // 每天刷新订单概率(%)
static const NSInteger  kCharmPerAnimal = 2;          // 每只动物增加的形象值
static const NSInteger  kCharmPerFacility = 3;        // 每个设施增加的形象值
static const NSInteger  kTouristPerAppeal = 2;        // 每点吸引力每日游客收入
static const NSInteger  kExpiredCharmPenalty = 3;     // 订单过期扣除的形象值

static NSString *const kSaveKey = @"PocketHarvest_Save_v1";

// ---- 作物表：名称 / 种子成本 / 基础售价 / 生长天数 / 成熟颜色 ----
typedef struct {
    NSString *name;
    NSInteger seedCost;
    NSInteger basePrice;
    NSInteger growDays;
    CGFloat r, g, b;
} CropDef;
static const CropDef kCrops[kCropCount] = {
    {@"生菜",    50,   90, 2, 0.42, 0.80, 0.42},
    {@"草莓",   120,  240, 4, 0.96, 0.36, 0.45},
    {@"番茄",   200,  420, 6, 0.93, 0.33, 0.22},
    {@"玉米",   350,  800, 8, 0.99, 0.83, 0.30},
};

// ---- 动物表：名称 / 名 product / 购买价 / 每日产品价值 ----
typedef struct {
    NSString *name;
    NSString *product;
    NSInteger cost;
    NSInteger productValue;
} AnimalDef;
static const AnimalDef kAnimals[kAnimalCount] = {
    {@"鸡", @"鸡蛋", 300,  70},
    {@"牛", @"牛奶", 900, 200},
    {@"羊", @"羊毛", 550, 130},
};

// ---- 观光设施表：名称 / 建造价 / 吸引力 ----
typedef struct {
    NSString *name;
    NSInteger cost;
    NSInteger appeal;
} FacilityDef;
static const FacilityDef kFacilities[kFacilityCount] = {
    {@"花田",     500,  5},
    {@"露营地",  1200, 10},
    {@"运动场",  2000, 16},
    {@"热气球",  3500, 25},
};

// ---- 派生数值 ----
static NSInteger imax(NSInteger a, NSInteger b) { return a > b ? a : b; }
static NSInteger imin(NSInteger a, NSInteger b) { return a < b ? a : b; }
static NSInteger jsonInt(id v) {
    if ([v isKindOfClass:[NSNumber class]] || [v isKindOfClass:[NSString class]]) {
        return [v integerValue];
    }
    return 0;
}
static CGFloat qualityMult(NSInteger lv) { return 1.0 + 0.5 * (lv - 1); }              // Lv1×1.0 ... Lv5×3.0
static NSInteger upgradeCostFor(NSInteger cropIdx, NSInteger curLv) {
    return kCrops[cropIdx].seedCost * 4 * curLv;                                       // 升级费用
}
// 单份售价 = 基础价 × 品质倍率 (lv+1)/2，四舍五入取整
static NSInteger cropSellUnitValueFor(NSInteger basePrice, NSInteger lv) {
    return (basePrice * (lv + 1) + 1) / 2;
}

// ============================================================================
// 绘图小工具（纯代码绘制：圆角矩形 / 圆形 / 椭圆 / 云朵 / 按钮）
// ============================================================================
static SKColor *SKRGB(CGFloat r, CGFloat g, CGFloat b) {
    return [SKColor colorWithRed:r green:g blue:b alpha:1.0];
}
static SKColor *SKRGBA(CGFloat r, CGFloat g, CGFloat b, CGFloat a) {
    return [SKColor colorWithRed:r green:g blue:b alpha:a];
}
static SKColor *SKDarken(SKColor *c, CGFloat f) {
    CGFloat r = 0, g = 0, b = 0, a = 0;
    [c getRed:&r green:&g blue:&b alpha:&a];
    return [SKColor colorWithRed:r * f green:g * f blue:b * f alpha:1.0];
}

static SKShapeNode *roundedRectNode(CGRect rect, CGFloat radius, SKColor *fill, SKColor *stroke, CGFloat lw) {
    SKShapeNode *n = [SKShapeNode shapeNodeWithRect:rect cornerRadius:radius];
    n.fillColor = fill;
    n.strokeColor = stroke;
    n.lineWidth = lw;
    return n;
}
static SKShapeNode *circleNode(CGFloat r, SKColor *fill, SKColor *stroke, CGFloat lw) {
    SKShapeNode *n = [SKShapeNode shapeNodeWithCircleOfRadius:r];
    n.fillColor = fill;
    n.strokeColor = stroke;
    n.lineWidth = lw;
    return n;
}
static SKShapeNode *ellipseNode(CGRect rect, SKColor *fill) {
    SKShapeNode *n = [SKShapeNode shapeNodeWithEllipseInRect:rect];
    n.fillColor = fill;
    n.strokeColor = [SKColor clearColor];
    return n;
}
static SKLabelNode *makeLabel(NSString *text, CGFloat size, SKColor *color) {
    SKLabelNode *l = [SKLabelNode labelNodeWithText:text];
    l.fontSize = size;
    l.fontColor = color;
    l.horizontalAlignmentMode = SKLabelHorizontalAlignmentModeCenter;
    l.verticalAlignmentMode = SKLabelVerticalAlignmentModeCenter;
    return l;
}
static SKNode *makeCloudNode(void) {
    SKNode *c = [SKNode node];
    SKColor *w = SKRGBA(1, 1, 1, 0.92);
    [c addChild:circleNode(14, w, nil, 0)];
    SKShapeNode *b1 = circleNode(19, w, nil, 0); b1.position = CGPointMake(-20, -3); [c addChild:b1];
    SKShapeNode *b2 = circleNode(12, w, nil, 0); b2.position = CGPointMake(19, -4);  [c addChild:b2];
    return c;
}
// 开罗风立体按钮：底部深色阴影块 + 主色块 + 白描边 + 居中标题
static SKNode *makeButtonNode(NSString *title, SKColor *fill, NSString *name,
                              CGFloat w, CGFloat h, CGFloat fontSize) {
    SKNode *b = [SKNode node];
    b.name = name;
    SKShapeNode *shadow = roundedRectNode(CGRectMake(-w / 2, -h / 2 - 3, w, h), 12,
                                          SKDarken(fill, 0.62), nil, 0);
    [b addChild:shadow];
    SKShapeNode *bg = roundedRectNode(CGRectMake(-w / 2, -h / 2, w, h), 12,
                                      fill, SKRGBA(1, 1, 1, 0.7), 1.5);
    [b addChild:bg];
    SKLabelNode *l = makeLabel(title, fontSize, [SKColor whiteColor]);
    [b addChild:l];
    return b;
}

// ============================================================================
// 标题场景：新的农场 / 继续游戏（含覆盖存档确认）
// ============================================================================
@interface TitleScene : SKScene
@property (nonatomic, copy) void (^startHandler)(BOOL fresh);
@end

@implementation TitleScene {
    NSMutableArray<SKNode *> *clouds;
    SKNode *confirmNode;
    SKNode *toastNode;
    NSTimeInterval lastT;
}

- (instancetype)initWithSize:(CGSize)size {
    self = [super initWithSize:CGSizeMake(kDesignW, kDesignH)];
    if (self) {
        self.scaleMode = SKSceneScaleModeAspectFit;
        self.backgroundColor = SKRGB(0.55, 0.82, 0.97);
        clouds = [NSMutableArray array];
        [self setupTitle];
    }
    return self;
}

- (void)setupTitle {
    // 太阳
    SKShapeNode *glow = circleNode(46, SKRGBA(1, 0.95, 0.6, 0.45), nil, 0);
    glow.position = CGPointMake(322, 742); glow.zPosition = 1;
    [self addChild:glow];
    SKShapeNode *sun = circleNode(30, SKRGB(1.0, 0.87, 0.40), SKRGBA(1, 0.95, 0.7, 0.9), 2);
    sun.position = CGPointMake(322, 742); sun.zPosition = 2;
    [self addChild:sun];
    // 云
    CGFloat cxs[3] = {70, 215, 330};
    CGFloat cys[3] = {690, 620, 545};
    for (int i = 0; i < 3; i++) {
        SKNode *c = makeCloudNode();
        c.position = CGPointMake(cxs[i], cys[i]);
        c.zPosition = 1;
        [self addChild:c];
        [clouds addObject:c];
    }
    // 远处山丘
    SKShapeNode *h1 = ellipseNode(CGRectMake(80 - 215, -55 - 105, 430, 210), SKRGB(0.55, 0.78, 0.44));
    h1.zPosition = 1; [self addChild:h1];
    SKShapeNode *h2 = ellipseNode(CGRectMake(335 - 200, -70 - 95, 400, 190), SKRGB(0.47, 0.71, 0.38));
    h2.zPosition = 1; [self addChild:h2];
    // 标题
    SKLabelNode *title = makeLabel(@"晴空农场物语", 46, SKRGB(0.20, 0.42, 0.24));
    title.position = CGPointMake(kDesignW / 2, 596); title.zPosition = 5;
    [self addChild:title];
    SKLabelNode *sub = makeLabel(@"Pocket Harvest · 纯代码农场经营", 14, SKRGB(0.28, 0.44, 0.55));
    sub.position = CGPointMake(kDesignW / 2, 548); sub.zPosition = 5;
    [self addChild:sub];
    // 按钮
    BOOL hasSave = ([[NSUserDefaults standardUserDefaults] objectForKey:kSaveKey] != nil);
    SKNode *bNew = makeButtonNode(@"新的农场", SKRGB(0.36, 0.72, 0.38), @"btnNew", 220, 62, 22);
    bNew.position = CGPointMake(kDesignW / 2, 420); bNew.zPosition = 5;
    [self addChild:bNew];
    SKNode *bCont = makeButtonNode(@"继续游戏", SKRGB(0.35, 0.62, 0.90), @"btnCont", 220, 62, 22);
    bCont.position = CGPointMake(kDesignW / 2, 336); bCont.zPosition = 5;
    if (!hasSave) bCont.alpha = 0.45;
    [self addChild:bCont];
    SKLabelNode *foot = makeLabel(@"SpriteKit · NSUserDefaults 存档 · 无图片资源", 11,
                                  SKRGBA(0.2, 0.3, 0.4, 0.55));
    foot.position = CGPointMake(kDesignW / 2, 40); foot.zPosition = 5;
    [self addChild:foot];
}

- (void)update:(NSTimeInterval)currentTime {
    NSTimeInterval dt = (lastT > 0) ? (currentTime - lastT) : 0;
    lastT = currentTime;
    if (dt <= 0) return;
    if (dt > 0.5) dt = 0.5;
    for (SKNode *c in clouds) {
        CGPoint cp = c.position;
        cp.x += 12 * dt;
        if (cp.x > kDesignW + 50) cp.x = -50;
        c.position = cp;
    }
}

- (void)showConfirm {
    [self hideConfirm];
    confirmNode = [SKNode node];
    confirmNode.zPosition = 200;
    SKShapeNode *bg = roundedRectNode(CGRectMake(0, 0, kDesignW, kDesignH), 0,
                                      SKRGBA(0, 0, 0, 0.45), nil, 0);
    bg.name = @"cfmBg";
    [confirmNode addChild:bg];
    SKShapeNode *card = roundedRectNode(CGRectMake(50, 330, 300, 180), 16,
                                        SKRGB(0.99, 0.97, 0.90), SKRGB(0.80, 0.72, 0.55), 2);
    [confirmNode addChild:card];
    SKLabelNode *t = makeLabel(@"覆盖已有农场？", 17, SKRGB(0.30, 0.25, 0.18));
    t.position = CGPointMake(200, 470); [confirmNode addChild:t];
    SKLabelNode *s = makeLabel(@"开始新农场将清除当前存档。", 12, SKRGB(0.50, 0.45, 0.38));
    s.position = CGPointMake(200, 442); [confirmNode addChild:s];
    SKNode *yes = makeButtonNode(@"确认覆盖", SKRGB(0.92, 0.45, 0.40), @"cfmYes", 124, 44, 15);
    yes.position = CGPointMake(135, 385); [confirmNode addChild:yes];
    SKNode *no = makeButtonNode(@"取消", SKRGB(0.55, 0.58, 0.62), @"cfmNo", 124, 44, 15);
    no.position = CGPointMake(268, 385); [confirmNode addChild:no];
    [self addChild:confirmNode];
}

- (void)hideConfirm {
    if (confirmNode) { [confirmNode removeFromParent]; confirmNode = nil; }
}

- (void)showTitleToast:(NSString *)msg {
    if (toastNode) { [toastNode removeAllActions]; [toastNode removeFromParent]; toastNode = nil; }
    SKNode *g = [SKNode node];
    g.zPosition = 300;
    g.position = CGPointMake(kDesignW / 2, 250);
    CGFloat w = msg.length * 14 + 30;
    SKShapeNode *bg = roundedRectNode(CGRectMake(-w / 2, -16, w, 32), 12,
                                      SKRGBA(0.15, 0.15, 0.2, 0.82), SKRGBA(1, 1, 1, 0.5), 1);
    [g addChild:bg];
    SKLabelNode *l = makeLabel(msg, 14, [SKColor whiteColor]);
    [g addChild:l];
    [self addChild:g];
    toastNode = g;
    SKAction *rm = [SKAction runBlock:^{
        [g removeFromParent];
        if (toastNode == g) toastNode = nil;
    }];
    [g runAction:[SKAction sequence:@[[SKAction waitForDuration:1.6],
                                      [SKAction fadeAlphaTo:0 duration:0.35], rm]]];
}

- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    UITouch *t = [touches anyObject];
    if (!t) return;
    CGPoint p = [t locationInNode:self];
    NSArray<SKNode *> *hits = [self nodesAtPoint:p];
    for (SKNode *h in hits) {
        SKNode *n = h;
        while (n && n.name.length == 0) n = n.parent;
        if (!n || n.name.length == 0) continue;
        if (confirmNode) {
            if ([n.name isEqualToString:@"cfmYes"]) {
                [self hideConfirm];
                if (self.startHandler) self.startHandler(YES);
                return;
            }
            if ([n.name isEqualToString:@"cfmNo"] || [n.name isEqualToString:@"cfmBg"]) {
                [self hideConfirm];
                return;
            }
            continue;
        }
        if ([n.name isEqualToString:@"btnNew"]) {
            BOOL hasSave = ([[NSUserDefaults standardUserDefaults] objectForKey:kSaveKey] != nil);
            if (hasSave) {
                [self showConfirm];
            } else if (self.startHandler) {
                self.startHandler(YES);
            }
            return;
        }
        if ([n.name isEqualToString:@"btnCont"]) {
            BOOL hasSave = ([[NSUserDefaults standardUserDefaults] objectForKey:kSaveKey] != nil);
            if (hasSave) {
                if (self.startHandler) self.startHandler(NO);
            } else {
                [self showTitleToast:@"还没有存档，点「新的农场」开始吧！"];
            }
            return;
        }
    }
}

@end

// ============================================================================
// 游戏主场景
// ============================================================================
typedef NS_ENUM(NSInteger, PHPanelKind) {
    PHPanelNone = 0,
    PHPanelCropInfo,
    PHPanelSeeds,
    PHPanelAnimals,
    PHPanelFacilities,
    PHPanelOrders,
    PHPanelBreed,
    PHPanelSell,
};

@interface GameScene : SKScene
@end

@implementation GameScene {
    // ---- 经济 / 时间 ----
    NSInteger day;
    NSInteger money;
    NSInteger charm;                                  // 农场形象值
    // ---- 田地 ----
    NSInteger plotCrop[kPlotCount];                   // -1 = 空地
    NSInteger plotGrowth[kPlotCount];                 // 已生长天数
    // ---- 品种品质（每作物 1..5）----
    NSInteger quality[kCropCount];
    // ---- 仓库：作物库存 / 名産品库存 ----
    NSInteger cropsInv[kCropCount];
    NSInteger goods[kAnimalCount];                    // 鸡蛋/牛奶/羊毛
    // ---- 动物与设施 ----
    NSInteger animals[kAnimalCount];
    NSInteger facilities[kFacilityCount];
    // ---- 订单 ----
    NSMutableArray<NSDictionary *> *orders;           // {c,q,m,i,e}

    // ---- UI ----
    SKNode *plotsLayer;
    SKLabelNode *pillDay, *pillMoney, *pillCharm, *pillAppeal;
    SKLabelNode *invLabel;
    SKNode *panelNode;
    PHPanelKind panelKind;
    NSInteger pendingPlot;
    NSMutableArray<NSDictionary *> *panelActions;
    SKNode *toastNode;
    NSMutableArray<SKNode *> *clouds;
    NSTimeInterval lastT;
}

// ---------------------------------------------------------------------------
// 初始化 / 存档
// ---------------------------------------------------------------------------
- (instancetype)initWithSize:(CGSize)size fresh:(BOOL)fresh {
    self = [super initWithSize:CGSizeMake(kDesignW, kDesignH)];
    if (self) {
        self.scaleMode = SKSceneScaleModeAspectFit;
        self.backgroundColor = SKRGB(0.55, 0.82, 0.97);
        clouds = [NSMutableArray array];
        orders = [NSMutableArray array];
        panelKind = PHPanelNone;
        pendingPlot = -1;
        if (fresh) {
            [self resetState];
            [[NSUserDefaults standardUserDefaults] removeObjectForKey:kSaveKey];
        } else {
            if (![self loadGame]) [self resetState];
        }
        [self setupScene];
        [self refreshAll];
        [[NSNotificationCenter defaultCenter] addObserver:self
                                                 selector:@selector(saveGame)
                                                     name:UIApplicationDidEnterBackgroundNotification
                                                   object:nil];
    }
    return self;
}

- (void)dealloc {
    [[NSNotificationCenter defaultCenter] removeObserver:self];
}

- (void)resetState {
    day = 1;
    money = kStartMoney;
    charm = 0;
    for (int i = 0; i < kCropCount; i++)    { quality[i] = 1; cropsInv[i] = 0; }
    for (int i = 0; i < kAnimalCount; i++)  { animals[i] = 0; goods[i] = 0; }
    for (int i = 0; i < kFacilityCount; i++) { facilities[i] = 0; }
    for (int i = 0; i < kPlotCount; i++)    { plotCrop[i] = -1; plotGrowth[i] = 0; }
    [orders removeAllObjects];
    [self spawnOrder];
}

- (NSArray *)numArrayFrom:(const NSInteger *)src count:(NSInteger)n {
    NSMutableArray *a = [NSMutableArray arrayWithCapacity:(NSUInteger)n];
    for (NSInteger i = 0; i < n; i++) [a addObject:@(src[i])];
    return a;
}

- (void)saveGame {
    NSMutableDictionary *d = [NSMutableDictionary dictionary];
    d[@"day"] = @(day);
    d[@"money"] = @(money);
    d[@"charm"] = @(charm);
    NSMutableArray *plots = [NSMutableArray array];
    for (int i = 0; i < kPlotCount; i++) {
        [plots addObject:@{@"c": @(plotCrop[i]), @"g": @(plotGrowth[i])}];
    }
    d[@"plots"] = plots;
    d[@"quality"] = [self numArrayFrom:quality count:kCropCount];
    d[@"animals"] = [self numArrayFrom:animals count:kAnimalCount];
    d[@"goods"] = [self numArrayFrom:goods count:kAnimalCount];
    d[@"cropsInv"] = [self numArrayFrom:cropsInv count:kCropCount];
    d[@"facilities"] = [self numArrayFrom:facilities count:kFacilityCount];
    d[@"orders"] = [NSMutableArray arrayWithArray:orders];
    NSError *err = nil;
    NSData *data = [NSJSONSerialization dataWithJSONObject:d options:0 error:&err];
    if (data) {
        [[NSUserDefaults standardUserDefaults] setObject:data forKey:kSaveKey];
    }
}

- (BOOL)loadIntArray:(id)v into:(NSInteger *)dst count:(NSInteger)n min:(NSInteger)lo max:(NSInteger)hi {
    if (![v isKindOfClass:[NSArray class]]) return NO;
    NSArray *a = (NSArray *)v;
    if ((NSInteger)a.count != n) return NO;
    for (NSInteger i = 0; i < n; i++) {
        id x = a[(NSUInteger)i];
        if (![x isKindOfClass:[NSNumber class]] && ![x isKindOfClass:[NSString class]]) return NO;
        dst[i] = imax(lo, imin(hi, [x integerValue]));
    }
    return YES;
}

- (BOOL)loadGame {
    NSData *data = [[NSUserDefaults standardUserDefaults] objectForKey:kSaveKey];
    if (!data) return NO;
    NSError *err = nil;
    id obj = [NSJSONSerialization JSONObjectWithData:data options:0 error:&err];
    if (![obj isKindOfClass:[NSDictionary class]]) return NO;
    NSDictionary *d = (NSDictionary *)obj;

    day = jsonInt(d[@"day"]);
    if (day < 1) return NO;
    money = jsonInt(d[@"money"]);
    charm = jsonInt(d[@"charm"]);

    NSArray *plots = d[@"plots"];
    if (![plots isKindOfClass:[NSArray class]] || (NSInteger)plots.count != kPlotCount) return NO;
    for (int i = 0; i < kPlotCount; i++) {
        id pd = plots[(NSUInteger)i];
        if (![pd isKindOfClass:[NSDictionary class]]) return NO;
        plotCrop[i] = jsonInt(((NSDictionary *)pd)[@"c"]);
        plotGrowth[i] = jsonInt(((NSDictionary *)pd)[@"g"]);
    }
    if (![self loadIntArray:d[@"quality"]    into:quality    count:kCropCount    min:1 max:kMaxQuality]) return NO;
    if (![self loadIntArray:d[@"animals"]    into:animals    count:kAnimalCount  min:0 max:999]) return NO;
    if (![self loadIntArray:d[@"goods"]      into:goods      count:kAnimalCount  min:0 max:999999]) return NO;
    if (![self loadIntArray:d[@"cropsInv"]   into:cropsInv   count:kCropCount    min:0 max:999999]) return NO;
    if (![self loadIntArray:d[@"facilities"] into:facilities count:kFacilityCount min:0 max:999]) return NO;

    [orders removeAllObjects];
    NSArray *os = d[@"orders"];
    if ([os isKindOfClass:[NSArray class]]) {
        for (id x in os) {
            if ([x isKindOfClass:[NSDictionary class]]) [orders addObject:x];
        }
    }
    return YES;
}

// ---------------------------------------------------------------------------
// 场景搭建
// ---------------------------------------------------------------------------
- (CGPoint)plotCenter:(NSInteger)i {
    NSInteger r = i / kPlotCols;
    NSInteger c = i % kPlotCols;
    CGFloat gridW = kPlotCols * kPlotW + (kPlotCols - 1) * kPlotGapX;
    CGFloat startX = (kDesignW - gridW) / 2 + kPlotW / 2;
    CGFloat topY = 789 - kPlotH / 2;   // 草地顶边 802 下方留边
    CGFloat x = startX + c * (kPlotW + kPlotGapX);
    CGFloat y = topY - r * (kPlotH + kPlotGapY);
    return CGPointMake(x, y);
}

- (void)setupScene {
    // 远山（底部装饰）
    SKShapeNode *h1 = ellipseNode(CGRectMake(70 - 215, -60 - 100, 430, 200), SKRGB(0.55, 0.78, 0.44));
    h1.zPosition = 1; [self addChild:h1];
    SKShapeNode *h2 = ellipseNode(CGRectMake(340 - 200, -75 - 90, 400, 180), SKRGB(0.47, 0.71, 0.38));
    h2.zPosition = 1; [self addChild:h2];
    // 云（update: 中漂移）
    for (int i = 0; i < 2; i++) {
        SKNode *c = makeCloudNode();
        c.position = CGPointMake(i == 0 ? 90 : 300, 843);
        c.zPosition = 2;
        c.alpha = 0.9;
        [self addChild:c];
        [clouds addObject:c];
    }
    // 草田地基
    SKShapeNode *grass = roundedRectNode(CGRectMake(8, 540, 384, 262), 18,
                                         SKRGB(0.60, 0.83, 0.47), SKRGB(0.45, 0.68, 0.36), 2);
    grass.zPosition = 5;
    [self addChild:grass];
    // 田地块层
    plotsLayer = [SKNode node];
    plotsLayer.zPosition = 6;
    [self addChild:plotsLayer];
    // 仓库一览
    invLabel = makeLabel(@"", 10, SKRGB(0.22, 0.34, 0.22));
    invLabel.position = CGPointMake(kDesignW / 2, 522);
    invLabel.zPosition = 7;
    [self addChild:invLabel];
    // 顶部信息胶囊
    pillDay    = [self addPillAtX:50  width:84  initial:@"第1天"];
    pillMoney  = [self addPillAtX:150 width:104 initial:@"¥1000"];
    pillCharm  = [self addPillAtX:255 width:92  initial:@"形象0"];
    pillAppeal = [self addPillAtX:352 width:92  initial:@"吸引0"];
    pillMoney.fontColor = SKRGB(0.85, 0.52, 0.10);
    pillCharm.fontColor = SKRGB(0.85, 0.35, 0.50);
    pillAppeal.fontColor = SKRGB(0.50, 0.40, 0.80);
    // 功能按钮（3×2 小按钮 + 出售/推进一天）
    [self addButton:@"种植情报" color:SKRGB(0.36, 0.72, 0.38) name:@"btn:plant"
                  x:68 y:486 w:120 h:44 fs:14];
    [self addButton:@"全部收获" color:SKRGB(0.95, 0.62, 0.24) name:@"btn:harvest"
                  x:200 y:486 w:120 h:44 fs:14];
    [self addButton:@"动物牧场" color:SKRGB(0.93, 0.52, 0.62) name:@"btn:animals"
                  x:332 y:486 w:120 h:44 fs:14];
    [self addButton:@"观光设施" color:SKRGB(0.62, 0.55, 0.88) name:@"btn:facilities"
                  x:68 y:434 w:120 h:44 fs:14];
    [self addButton:@"出荷订单" color:SKRGB(0.35, 0.62, 0.90) name:@"btn:orders"
                  x:200 y:434 w:120 h:44 fs:14];
    [self addButton:@"品种改良" color:SKRGB(0.30, 0.72, 0.68) name:@"btn:breed"
                  x:332 y:434 w:120 h:44 fs:14];
    [self addButton:@"出售仓库" color:SKRGB(0.93, 0.75, 0.28) name:@"btn:sell"
                  x:68 y:372 w:120 h:44 fs:14];
    [self addButton:@"▶ 推进一天" color:SKRGB(0.92, 0.42, 0.35) name:@"btn:day"
                  x:266 y:372 w:252 h:52 fs:19];
    // 提示 & 水印
    SKLabelNode *hint = makeLabel(@"点空地种植 · 点成熟作物收获", 11,
                                  SKRGBA(0.20, 0.32, 0.45, 0.85));
    hint.position = CGPointMake(kDesignW / 2, 330);
    hint.zPosition = 10;
    [self addChild:hint];
    SKLabelNode *wm = makeLabel(@"晴空农场物语 · Pocket Harvest", 10,
                                SKRGBA(0.2, 0.3, 0.4, 0.45));
    wm.position = CGPointMake(kDesignW / 2, 20);
    wm.zPosition = 3;
    [self addChild:wm];
}

- (SKLabelNode *)addPillAtX:(CGFloat)x width:(CGFloat)w initial:(NSString *)text {
    SKNode *p = [SKNode node];
    SKShapeNode *bg = roundedRectNode(CGRectMake(-w / 2, -15, w, 30), 15,
                                      SKRGBA(1, 1, 1, 0.88), SKRGBA(0.65, 0.78, 0.92, 0.9), 1);
    [p addChild:bg];
    SKLabelNode *l = makeLabel(text, 12, SKRGB(0.25, 0.30, 0.40));
    [p addChild:l];
    p.position = CGPointMake(x, 843);
    p.zPosition = 10;
    [self addChild:p];
    return l;
}

- (void)addButton:(NSString *)title color:(SKColor *)c name:(NSString *)name
                x:(CGFloat)x y:(CGFloat)y w:(CGFloat)w h:(CGFloat)h fs:(CGFloat)fs {
    SKNode *b = makeButtonNode(title, c, name, w, h, fs);
    b.position = CGPointMake(x, y);
    b.zPosition = 10;
    [self addChild:b];
}

- (void)didMoveToView:(SKView *)view {
    // 场景已在 init 中构建完毕；此处无需额外操作
}

- (void)update:(NSTimeInterval)currentTime {
    NSTimeInterval dt = (lastT > 0) ? (currentTime - lastT) : 0;
    lastT = currentTime;
    if (dt <= 0) return;
    if (dt > 0.5) dt = 0.5;
    for (SKNode *c in clouds) {
        CGPoint cp = c.position;
        cp.x += 10 * dt;
        if (cp.x > kDesignW + 50) cp.x = -50;
        c.position = cp;
    }
}

// ---------------------------------------------------------------------------
// 刷新显示
// ---------------------------------------------------------------------------
- (NSInteger)appealTotal {
    NSInteger s = 0;
    for (int i = 0; i < kFacilityCount; i++) s += facilities[i] * kFacilities[i].appeal;
    return s;
}

- (NSInteger)touristIncome {
    return [self appealTotal] * kTouristPerAppeal + charm / 5;
}

- (void)refreshAll {
    [self refreshTop];
    [self refreshInvLine];
    [self refreshPlots];
}

- (void)refreshTop {
    pillDay.text = [NSString stringWithFormat:@"第%ld天", (long)day];
    pillMoney.text = [NSString stringWithFormat:@"¥%ld", (long)money];
    pillCharm.text = [NSString stringWithFormat:@"形象%ld", (long)charm];
    pillAppeal.text = [NSString stringWithFormat:@"吸引%ld", (long)[self appealTotal]];
}

- (void)refreshInvLine {
    NSMutableArray<NSString *> *parts = [NSMutableArray array];
    for (int i = 0; i < kCropCount; i++) {
        if (cropsInv[i] > 0) {
            [parts addObject:[NSString stringWithFormat:@"%@%ld", kCrops[i].name, (long)cropsInv[i]]];
        }
    }
    for (int i = 0; i < kAnimalCount; i++) {
        if (goods[i] > 0) {
            [parts addObject:[NSString stringWithFormat:@"%@%ld", kAnimals[i].product, (long)goods[i]]];
        }
    }
    if (parts.count == 0) {
        invLabel.text = @"仓库空空如也——种点作物、养点动物吧";
    } else {
        invLabel.text = [NSString stringWithFormat:@"仓库: %@", [parts componentsJoinedByString:@" "]];
    }
}

- (void)refreshPlots {
    [plotsLayer removeAllChildren];
    for (NSInteger i = 0; i < kPlotCount; i++) {
        CGPoint ct = [self plotCenter:i];
        SKNode *plot = [SKNode node];
        plot.name = [NSString stringWithFormat:@"plot:%ld", (long)i];
        plot.position = ct;
        // 土壤
        SKShapeNode *soil = roundedRectNode(CGRectMake(-kPlotW / 2, -kPlotH / 2, kPlotW, kPlotH), 10,
                                            SKRGB(0.72, 0.55, 0.38), SKRGB(0.48, 0.34, 0.22), 2);
        [plot addChild:soil];
        SKShapeNode *inner = roundedRectNode(CGRectMake(-kPlotW / 2 + 6, -kPlotH / 2 + 6,
                                                        kPlotW - 12, kPlotH - 12), 8,
                                             SKRGB(0.64, 0.47, 0.32), nil, 0);
        [plot addChild:inner];

        NSInteger c = plotCrop[i];
        if (c < 0) {
            SKLabelNode *plus = makeLabel(@"+", 16, SKRGBA(1, 1, 1, 0.35));
            plus.position = CGPointMake(0, 2);
            [plot addChild:plus];
        } else {
            const CropDef *C = &kCrops[c];
            NSInteger gd = C->growDays;
            NSInteger g = plotGrowth[i];
            // 生长阶段：0 种子 → 1 发芽 → 2 成熟
            NSInteger stage = (g >= gd) ? 2 : ((g * 2 >= gd) ? 1 : 0);
            SKLabelNode *nm = makeLabel(C->name, 9, SKRGB(0.30, 0.22, 0.15));
            nm.position = CGPointMake(0, kPlotH / 2 - 9);
            [plot addChild:nm];
            if (stage == 0) {
                SKShapeNode *seed = circleNode(4, SKRGB(0.42, 0.30, 0.18), nil, 0);
                seed.position = CGPointMake(0, -4);
                [plot addChild:seed];
            } else if (stage == 1) {
                SKShapeNode *stem = circleNode(7, SKRGB(0.35, 0.72, 0.35), nil, 0);
                stem.position = CGPointMake(0, -8);
                [plot addChild:stem];
                SKShapeNode *leaf1 = circleNode(4, SKRGB(0.45, 0.82, 0.40), nil, 0);
                leaf1.position = CGPointMake(-5, -2);
                [plot addChild:leaf1];
                SKShapeNode *leaf2 = circleNode(4, SKRGB(0.45, 0.82, 0.40), nil, 0);
                leaf2.position = CGPointMake(5, -2);
                [plot addChild:leaf2];
            } else {
                SKShapeNode *fruit = circleNode(15, SKRGB(C->r, C->g, C->b),
                                                SKRGBA(1, 1, 1, 0.85), 2);
                fruit.position = CGPointMake(0, -4);
                SKAction *pulse = [SKAction sequence:@[[SKAction scaleTo:1.10 duration:0.5],
                                                       [SKAction scaleTo:1.0 duration:0.5]]];
                [fruit runAction:[SKAction repeatActionForever:pulse]];
                [plot addChild:fruit];
            }
            SKLabelNode *pg;
            if (stage == 2) {
                pg = makeLabel(@"成熟!", 10, SKRGB(0.85, 0.25, 0.15));
            } else {
                pg = makeLabel([NSString stringWithFormat:@"第%ld/%ld天", (long)g, (long)gd],
                               9, SKRGB(0.35, 0.28, 0.20));
            }
            pg.position = CGPointMake(0, -kPlotH / 2 + 9);
            [plot addChild:pg];
        }
        [plotsLayer addChild:plot];
    }
}

// ---------------------------------------------------------------------------
// 提示浮条（支持多行）
// ---------------------------------------------------------------------------
- (void)showToast:(NSString *)msg {
    if (toastNode) {
        [toastNode removeAllActions];
        [toastNode removeFromParent];
        toastNode = nil;
    }
    NSArray<NSString *> *lines = [msg componentsSeparatedByString:@"\n"];
    CGFloat maxLen = 0;
    for (NSString *l in lines) {
        if ((CGFloat)l.length > maxLen) maxLen = (CGFloat)l.length;
    }
    CGFloat w = maxLen * 13 + 30;
    CGFloat h = lines.count * 18 + 14;
    if (w > kDesignW - 20) w = kDesignW - 20;
    SKNode *g = [SKNode node];
    g.zPosition = 300;
    g.position = CGPointMake(kDesignW / 2, 500);
    SKShapeNode *bg = roundedRectNode(CGRectMake(-w / 2, -h / 2, w, h), 12,
                                      SKRGBA(0.15, 0.15, 0.2, 0.82), SKRGBA(1, 1, 1, 0.5), 1);
    [g addChild:bg];
    SKLabelNode *l = makeLabel(msg, 13, [SKColor whiteColor]);
    l.numberOfLines = 0;
    [g addChild:l];
    [self addChild:g];
    toastNode = g;
    SKAction *rm = [SKAction runBlock:^{
        [g removeFromParent];
        if (toastNode == g) toastNode = nil;
    }];
    [g runAction:[SKAction sequence:@[[SKAction waitForDuration:1.6],
                                      [SKAction fadeAlphaTo:0 duration:0.35], rm]]];
}

// ---------------------------------------------------------------------------
// 触摸输入
// ---------------------------------------------------------------------------
- (SKNode *)namedNodeFrom:(SKNode *)n {
    while (n) {
        if (n.name.length > 0) return n;
        n = n.parent;
    }
    return nil;
}

- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    UITouch *t = [touches anyObject];
    if (!t) return;
    CGPoint p = [t locationInNode:self];
    NSArray<SKNode *> *hits = [self nodesAtPoint:p];

    if (panelNode) {
        // 面板打开时只响应面板内控件
        for (SKNode *h in hits) {
            SKNode *n = [self namedNodeFrom:h];
            if (!n) continue;
            if ([n.name isEqualToString:@"closePanel"] || [n.name isEqualToString:@"panelBg"]) {
                [self closePanel];
                return;
            }
            if ([n.name hasPrefix:@"opt:"]) {
                NSInteger i = [[n.name substringFromIndex:4] integerValue];
                if (i >= 0 && i < (NSInteger)panelActions.count) {
                    [self performPanelAction:panelActions[(NSUInteger)i]];
                }
                return;
            }
        }
        return;
    }

    for (SKNode *h in hits) {
        SKNode *n = [self namedNodeFrom:h];
        if (!n) continue;
        if ([n.name hasPrefix:@"plot:"]) {
            [self handlePlotTap:[[n.name substringFromIndex:5] integerValue]];
            return;
        }
        if ([n.name hasPrefix:@"btn:"]) {
            [self handleButton:n.name];
            return;
        }
    }
}

- (void)handleButton:(NSString *)fullName {
    NSString *key = [fullName substringFromIndex:4];   // 去掉 "btn:"
    if ([key isEqualToString:@"plant"])          { [self openPanelCropInfo]; }
    else if ([key isEqualToString:@"harvest"])   { [self harvestAll]; }
    else if ([key isEqualToString:@"animals"])   { [self openPanelAnimals]; }
    else if ([key isEqualToString:@"facilities"]){ [self openPanelFacilities]; }
    else if ([key isEqualToString:@"orders"])    { [self openPanelOrders]; }
    else if ([key isEqualToString:@"breed"])     { [self openPanelBreed]; }
    else if ([key isEqualToString:@"sell"])      { [self openPanelSell]; }
    else if ([key isEqualToString:@"day"])       { [self advanceDay]; }
}

// ---------------------------------------------------------------------------
// 田地交互：种植 / 收获
// ---------------------------------------------------------------------------
- (void)handlePlotTap:(NSInteger)i {
    if (i < 0 || i >= kPlotCount) return;
    NSInteger c = plotCrop[i];
    if (c < 0) {
        pendingPlot = i;
        [self openPanelSeeds];
        return;
    }
    NSInteger gd = kCrops[c].growDays;
    if (plotGrowth[i] >= gd) {
        // 收获入库
        cropsInv[c]++;
        plotCrop[i] = -1;
        plotGrowth[i] = 0;
        [self showToast:[NSString stringWithFormat:@"收获 %@！入库 +1", kCrops[c].name]];
        [self saveGame];
        [self refreshAll];
    } else {
        [self showToast:[NSString stringWithFormat:@"%@ 生长中…（第%ld/%ld天）",
                         kCrops[c].name, (long)plotGrowth[i], (long)gd]];
    }
}

- (void)doPlant:(NSInteger)cropIdx {
    if (cropIdx < 0 || cropIdx >= kCropCount) return;
    NSInteger p = pendingPlot;
    if (p < 0 || p >= kPlotCount) return;
    if (plotCrop[p] >= 0) {
        [self showToast:@"这块田已经种啦！"];
        return;
    }
    const CropDef *C = &kCrops[cropIdx];
    if (money < C->seedCost) {
        [self showToast:@"金币不够！"];
        return;
    }
    money -= C->seedCost;
    plotCrop[p] = cropIdx;
    plotGrowth[p] = 0;
    [self showToast:[NSString stringWithFormat:@"种下了 %@！", C->name]];
    [self closePanel];
    [self saveGame];
    [self refreshAll];
}

- (void)harvestAll {
    NSInteger n = 0;
    for (int i = 0; i < kPlotCount; i++) {
        if (plotCrop[i] >= 0 && plotGrowth[i] >= kCrops[plotCrop[i]].growDays) {
            cropsInv[plotCrop[i]]++;
            plotCrop[i] = -1;
            plotGrowth[i] = 0;
            n++;
        }
    }
    if (n == 0) {
        [self showToast:@"还没有成熟的作物哦"];
        return;
    }
    [self showToast:[NSString stringWithFormat:@"收成了 %ld 份作物，已入库！", (long)n]];
    [self saveGame];
    [self refreshAll];
}

// ---------------------------------------------------------------------------
// 动物 / 设施 / 改良 / 出售
// ---------------------------------------------------------------------------
- (void)buyAnimal:(NSInteger)idx {
    if (idx < 0 || idx >= kAnimalCount) return;
    const AnimalDef *A = &kAnimals[idx];
    if (money < A->cost) {
        [self showToast:@"金币不够！"];
        return;
    }
    money -= A->cost;
    animals[idx]++;
    charm += kCharmPerAnimal;
    [self showToast:[NSString stringWithFormat:@"买了一只%@！每天产%@（形象+%ld）",
                     A->name, A->product, (long)kCharmPerAnimal]];
    [self saveGame];
    [self refreshAll];
    [self openPanelAnimals];
}

- (void)buildFacility:(NSInteger)idx {
    if (idx < 0 || idx >= kFacilityCount) return;
    const FacilityDef *F = &kFacilities[idx];
    if (money < F->cost) {
        [self showToast:@"金币不够！"];
        return;
    }
    money -= F->cost;
    facilities[idx]++;
    charm += kCharmPerFacility;
    [self showToast:[NSString stringWithFormat:@"建好了 %@！吸引力+%ld", F->name, (long)F->appeal]];
    [self saveGame];
    [self refreshAll];
    [self openPanelFacilities];
}

- (void)upgradeQuality:(NSInteger)idx {
    if (idx < 0 || idx >= kCropCount) return;
    NSInteger lv = quality[idx];
    if (lv >= kMaxQuality) {
        [self showToast:@"已经是最高等级啦！"];
        return;
    }
    NSInteger cost = upgradeCostFor(idx, lv);
    if (money < cost) {
        [self showToast:@"金币不够！"];
        return;
    }
    money -= cost;
    quality[idx] = lv + 1;
    [self showToast:[NSString stringWithFormat:@"%@改良到 Lv%ld！售价×%.1f",
                     kCrops[idx].name, (long)(lv + 1), (double)qualityMult(lv + 1)]];
    [self saveGame];
    [self refreshAll];
    [self openPanelBreed];
}

- (BOOL)anyInventoryLeft {
    for (int i = 0; i < kCropCount; i++)   if (cropsInv[i] > 0) return YES;
    for (int i = 0; i < kAnimalCount; i++) if (goods[i] > 0)    return YES;
    return NO;
}

- (void)sellCrop:(NSInteger)idx {
    if (idx < 0 || idx >= kCropCount) return;
    NSInteger n = cropsInv[idx];
    if (n <= 0) return;
    NSInteger v = n * cropSellUnitValueFor(kCrops[idx].basePrice, quality[idx]);
    cropsInv[idx] = 0;
    money += v;
    [self showToast:[NSString stringWithFormat:@"售出 %@×%ld，+¥%ld",
                     kCrops[idx].name, (long)n, (long)v]];
    [self saveGame];
    [self refreshAll];
    if ([self anyInventoryLeft]) { [self openPanelSell]; } else { [self closePanel]; }
}

- (void)sellGood:(NSInteger)idx {
    if (idx < 0 || idx >= kAnimalCount) return;
    NSInteger n = goods[idx];
    if (n <= 0) return;
    NSInteger v = n * kAnimals[idx].productValue;
    goods[idx] = 0;
    money += v;
    [self showToast:[NSString stringWithFormat:@"售出 %@×%ld，+¥%ld",
                     kAnimals[idx].product, (long)n, (long)v]];
    [self saveGame];
    [self refreshAll];
    if ([self anyInventoryLeft]) { [self openPanelSell]; } else { [self closePanel]; }
}

- (void)sellAll {
    NSInteger total = 0;
    for (int i = 0; i < kCropCount; i++)   total += cropsInv[i] * cropSellUnitValueFor(kCrops[i].basePrice, quality[i]);
    for (int i = 0; i < kAnimalCount; i++) total += goods[i] * kAnimals[i].productValue;
    if (total <= 0) {
        [self showToast:@"仓库是空的！"];
        return;
    }
    for (int i = 0; i < kCropCount; i++)   cropsInv[i] = 0;
    for (int i = 0; i < kAnimalCount; i++) goods[i] = 0;
    money += total;
    [self showToast:[NSString stringWithFormat:@"大卖！全部售出 +¥%ld", (long)total]];
    [self saveGame];
    [self refreshAll];
    [self closePanel];
}

// ---------------------------------------------------------------------------
// 订单（出荷依頼）
// ---------------------------------------------------------------------------
- (void)spawnOrder {
    NSInteger c = (NSInteger)arc4random_uniform((uint32_t)kCropCount);
    NSInteger qty = 2 + (NSInteger)arc4random_uniform(5) + day / 8;
    if (qty > 9) qty = 9;
    NSInteger price = qty * kCrops[c].basePrice * 13 / 10;   // 基础价 1.3 倍
    NSInteger img = qty * 2 + 2;
    NSInteger expire = day + 4 + (NSInteger)arc4random_uniform(4);
    [orders addObject:@{@"c": @(c), @"q": @(qty), @"m": @(price), @"i": @(img), @"e": @(expire)}];
}

- (void)deliverOrder:(NSInteger)idx {
    if (idx < 0 || idx >= (NSInteger)orders.count) return;
    NSDictionary *o = orders[(NSUInteger)idx];
    NSInteger c = jsonInt(o[@"c"]);
    NSInteger q = jsonInt(o[@"q"]);
    NSInteger m = jsonInt(o[@"m"]);
    NSInteger im = jsonInt(o[@"i"]);
    if (c < 0 || c >= kCropCount) return;
    if (cropsInv[c] < q) {
        [self showToast:[NSString stringWithFormat:@"%@不够！需要%ld份，仓库只有%ld份",
                         kCrops[c].name, (long)q, (long)cropsInv[c]]];
        return;
    }
    cropsInv[c] -= q;
    money += m;
    charm += im;
    [orders removeObjectAtIndex:(NSUInteger)idx];
    [self showToast:[NSString stringWithFormat:@"订单完成！+¥%ld 形象+%ld", (long)m, (long)im]];
    [self saveGame];
    [self refreshAll];
    if (orders.count > 0) { [self openPanelOrders]; } else { [self closePanel]; }
}

// ---------------------------------------------------------------------------
// 天数推进：作物流长 / 动物产出 / 游客结算 / 订单刷新与过期
// ---------------------------------------------------------------------------
- (void)advanceDay {
    day++;
    // 1) 作物生长
    for (int i = 0; i < kPlotCount; i++) {
        if (plotCrop[i] >= 0) {
            NSInteger gd = kCrops[plotCrop[i]].growDays;
            if (plotGrowth[i] < gd) plotGrowth[i]++;
        }
    }
    // 2) 动物每日产出名産品
    NSInteger produced = 0;
    for (int i = 0; i < kAnimalCount; i++) {
        if (animals[i] > 0) {
            goods[i] += animals[i];
            produced += animals[i];
        }
    }
    // 3) 游客结算（吸引力 + 形象加成）
    NSInteger income = [self touristIncome];
    money += income;
    // 4) 订单过期 & 刷新
    NSMutableArray<NSDictionary *> *keep = [NSMutableArray array];
    NSInteger expired = 0;
    for (NSDictionary *o in orders) {
        if (jsonInt(o[@"e"]) < day) expired++;
        else [keep addObject:o];
    }
    [orders setArray:keep];
    if (expired > 0) charm = imax(0, charm - expired * kExpiredCharmPenalty);
    if ((NSInteger)orders.count < kMaxOrders &&
        (NSInteger)arc4random_uniform(100) < kOrderSpawnChance) {
        [self spawnOrder];
    }
    [self saveGame];
    [self refreshAll];
    // 5) 汇总提示
    NSMutableString *m = [NSMutableString stringWithFormat:@"☀ 第%ld天开始了！", (long)day];
    if (income > 0)   [m appendFormat:@"\n游客收入 +¥%ld", (long)income];
    if (produced > 0) [m appendFormat:@"\n动物产出名産品 %ld 份", (long)produced];
    if (expired > 0)  [m appendFormat:@"\n%ld 张订单过期（形象-%ld）",
                       (long)expired, (long)(expired * kExpiredCharmPenalty)];
    [self showToast:m];
}

// ---------------------------------------------------------------------------
// 面板系统（种植选种 / 动物 / 设施 / 订单 / 改良 / 出售）
// ---------------------------------------------------------------------------
- (void)closePanel {
    if (panelNode) {
        [panelNode removeFromParent];
        panelNode = nil;
    }
    panelKind = PHPanelNone;
    panelActions = nil;
    pendingPlot = -1;
}

- (void)showPanelKind:(PHPanelKind)kind
                title:(NSString *)title
             subtitle:(NSString *)sub
                 rows:(NSArray<NSDictionary *> *)rows
              actions:(NSArray<NSDictionary *> *)actions {
    [self closePanel];
    panelKind = kind;
    panelActions = [actions mutableCopy];

    CGFloat cardW = 356;
    CGFloat rowH = 42, rowGap = 6, headerH = 76;
    CGFloat cardH = headerH + rows.count * (rowH + rowGap) + 14;
    CGFloat cardX = (kDesignW - cardW) / 2;
    CGFloat cardY = (kDesignH - cardH) / 2;

    panelNode = [SKNode node];
    panelNode.zPosition = 100;
    // 遮罩
    SKShapeNode *bg = roundedRectNode(CGRectMake(0, 0, kDesignW, kDesignH), 0,
                                      SKRGBA(0, 0, 0, 0.45), nil, 0);
    bg.name = @"panelBg";
    [panelNode addChild:bg];
    // 卡片
    SKShapeNode *card = roundedRectNode(CGRectMake(cardX, cardY, cardW, cardH), 16,
                                        SKRGB(0.99, 0.97, 0.90), SKRGB(0.80, 0.72, 0.55), 2);
    [panelNode addChild:card];
    // 标题 / 副标题
    SKLabelNode *tl = makeLabel(title, 19, SKRGB(0.30, 0.25, 0.18));
    tl.position = CGPointMake(kDesignW / 2 - 12, cardY + cardH - 26);
    [panelNode addChild:tl];
    if (sub.length > 0) {
        SKLabelNode *sl = makeLabel(sub, 11, SKRGB(0.50, 0.45, 0.38));
        sl.position = CGPointMake(kDesignW / 2, cardY + cardH - 48);
        [panelNode addChild:sl];
    }
    // 关闭按钮
    SKNode *close = [SKNode node];
    close.name = @"closePanel";
    SKShapeNode *cb = circleNode(14, SKRGB(0.92, 0.45, 0.40), SKRGBA(1, 1, 1, 0.8), 1.5);
    [close addChild:cb];
    SKLabelNode *xl = makeLabel(@"✕", 13, [SKColor whiteColor]);
    [close addChild:xl];
    close.position = CGPointMake(cardX + cardW - 24, cardY + cardH - 24);
    [panelNode addChild:close];
    // 选项行
    for (NSInteger i = 0; i < (NSInteger)rows.count; i++) {
        NSDictionary *row = rows[(NSUInteger)i];
        CGFloat ry = cardY + cardH - headerH - rowH / 2 - i * (rowH + rowGap);
        BOOL ok = [row[@"ok"] boolValue];
        SKNode *btn = [SKNode node];
        btn.name = [NSString stringWithFormat:@"opt:%ld", (long)i];
        SKColor *fill = ok ? SKRGB(1, 1, 1) : SKRGB(0.88, 0.87, 0.84);
        SKShapeNode *rb = roundedRectNode(CGRectMake(cardX + 13, ry - rowH / 2,
                                                     cardW - 26, rowH), 10,
                                          fill, SKRGB(0.85, 0.80, 0.70), 1);
        [btn addChild:rb];
        SKColor *lc = ok ? SKRGB(0.25, 0.22, 0.18) : SKRGB(0.55, 0.53, 0.50);
        SKLabelNode *l = makeLabel(row[@"l"] ?: @"", 13, lc);
        l.horizontalAlignmentMode = SKLabelHorizontalAlignmentModeLeft;
        l.position = CGPointMake(cardX + 26, ry);
        [btn addChild:l];
        SKLabelNode *r = makeLabel(row[@"r"] ?: @"", 12,
                                   ok ? SKRGB(0.30, 0.45, 0.30) : SKRGB(0.55, 0.53, 0.50));
        r.horizontalAlignmentMode = SKLabelHorizontalAlignmentModeRight;
        r.position = CGPointMake(cardX + cardW - 26, ry);
        [btn addChild:r];
        [panelNode addChild:btn];
    }
    [self addChild:panelNode];
}

- (void)performPanelAction:(NSDictionary *)act {
    NSString *a = act[@"act"];
    NSInteger idx = jsonInt(act[@"idx"]);
    if ([a isEqualToString:@"seed"])          { [self doPlant:idx]; }
    else if ([a isEqualToString:@"info"])     { [self showToast:@"点一块空地就能种下它"]; }
    else if ([a isEqualToString:@"animal"])   { [self buyAnimal:idx]; }
    else if ([a isEqualToString:@"facility"]) { [self buildFacility:idx]; }
    else if ([a isEqualToString:@"breed"])    { [self upgradeQuality:idx]; }
    else if ([a isEqualToString:@"order"])    { [self deliverOrder:idx]; }
    else if ([a isEqualToString:@"sellCrop"]) { [self sellCrop:idx]; }
    else if ([a isEqualToString:@"sellGood"]) { [self sellGood:idx]; }
    else if ([a isEqualToString:@"sellAll"])  { [self sellAll]; }
}

// ---- 各面板构建 ----
- (void)openPanelCropInfo {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    for (int i = 0; i < kCropCount; i++) {
        const CropDef *C = &kCrops[i];
        [rows addObject:@{
            @"l": [NSString stringWithFormat:@"%@  Lv%ld(×%.1f)",
                   C->name, (long)quality[i], (double)qualityMult(quality[i])],
            @"r": [NSString stringWithFormat:@"种子¥%ld·%ld天·售¥%ld",
                   (long)C->seedCost, (long)C->growDays,
                   (long)cropSellUnitValueFor(C->basePrice, quality[i])],
            @"ok": @(YES),
        }];
        [acts addObject:@{@"act": @"info", @"idx": @(i)}];
    }
    [self showPanelKind:PHPanelCropInfo title:@"作物情报"
               subtitle:@"点空地即可种植 · 品种改良可提品质"
                   rows:rows actions:acts];
}

- (void)openPanelSeeds {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    for (int i = 0; i < kCropCount; i++) {
        const CropDef *C = &kCrops[i];
        [rows addObject:@{
            @"l": C->name,
            @"r": [NSString stringWithFormat:@"种子¥%ld·%ld天·售¥%ld",
                   (long)C->seedCost, (long)C->growDays, (long)C->basePrice],
            @"ok": @(money >= C->seedCost),
        }];
        [acts addObject:@{@"act": @"seed", @"idx": @(i)}];
    }
    [self showPanelKind:PHPanelSeeds title:@"选择种子"
               subtitle:[NSString stringWithFormat:@"种到选中的田 · 金币¥%ld", (long)money]
                   rows:rows actions:acts];
}

- (void)openPanelAnimals {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    for (int i = 0; i < kAnimalCount; i++) {
        const AnimalDef *A = &kAnimals[i];
        [rows addObject:@{
            @"l": [NSString stringWithFormat:@"%@ ×%ld", A->name, (long)animals[i]],
            @"r": [NSString stringWithFormat:@"¥%ld·日产%@¥%ld",
                   (long)A->cost, A->product, (long)A->productValue],
            @"ok": @(money >= A->cost),
        }];
        [acts addObject:@{@"act": @"animal", @"idx": @(i)}];
    }
    [self showPanelKind:PHPanelAnimals title:@"动物牧场"
               subtitle:@"每天自动产出并入账名産品"
                   rows:rows actions:acts];
}

- (void)openPanelFacilities {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    for (int i = 0; i < kFacilityCount; i++) {
        const FacilityDef *F = &kFacilities[i];
        [rows addObject:@{
            @"l": [NSString stringWithFormat:@"%@ ×%ld", F->name, (long)facilities[i]],
            @"r": [NSString stringWithFormat:@"¥%ld·吸引力+%ld",
                   (long)F->cost, (long)F->appeal],
            @"ok": @(money >= F->cost),
        }];
        [acts addObject:@{@"act": @"facility", @"idx": @(i)}];
    }
    [self showPanelKind:PHPanelFacilities title:@"观光设施"
               subtitle:[NSString stringWithFormat:@"吸引力%ld·游客每天约贡献¥%ld",
                         (long)[self appealTotal], (long)[self touristIncome]]
                   rows:rows actions:acts];
}

- (void)openPanelOrders {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    if (orders.count == 0) {
        [rows addObject:@{@"l": @"暂时没有出荷委托", @"r": @"—", @"ok": @(NO)}];
        [acts addObject:@{@"act": @"none"}];
    } else {
        for (NSInteger i = 0; i < (NSInteger)orders.count; i++) {
            NSDictionary *o = orders[(NSUInteger)i];
            NSInteger c = jsonInt(o[@"c"]);
            NSInteger q = jsonInt(o[@"q"]);
            NSInteger m = jsonInt(o[@"m"]);
            NSInteger im = jsonInt(o[@"i"]);
            NSInteger e = jsonInt(o[@"e"]);
            NSInteger have = (c >= 0 && c < kCropCount) ? cropsInv[c] : 0;
            [rows addObject:@{
                @"l": [NSString stringWithFormat:@"%@ ×%ld（有%ld）",
                       (c >= 0 && c < kCropCount) ? kCrops[c].name : @"?", (long)q, (long)have],
                @"r": [NSString stringWithFormat:@"¥%ld 形象+%ld·余%ld天",
                       (long)m, (long)im, (long)imax(0, e - day)],
                @"ok": @(have >= q),
            }];
            [acts addObject:@{@"act": @"order", @"idx": @(i)}];
        }
    }
    [self showPanelKind:PHPanelOrders title:@"出荷订单"
               subtitle:@"交付仓库存货，赚金钱与形象"
                   rows:rows actions:acts];
}

- (void)openPanelBreed {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    for (int i = 0; i < kCropCount; i++) {
        NSInteger lv = quality[i];
        NSString *right;
        BOOL ok;
        if (lv >= kMaxQuality) {
            right = @"已满级";
            ok = NO;
        } else {
            NSInteger cost = upgradeCostFor(i, lv);
            right = [NSString stringWithFormat:@"¥%ld→×%.1f",
                     (long)cost, (double)qualityMult(lv + 1)];
            ok = (money >= cost);
        }
        [rows addObject:@{
            @"l": [NSString stringWithFormat:@"%@  Lv%ld", kCrops[i].name, (long)lv],
            @"r": right,
            @"ok": @(ok),
        }];
        [acts addObject:@{@"act": @"breed", @"idx": @(i)}];
    }
    [self showPanelKind:PHPanelBreed title:@"品种改良"
               subtitle:@"品质越高售价越高（最高Lv5×3.0）"
                   rows:rows actions:acts];
}

- (void)openPanelSell {
    NSMutableArray *rows = [NSMutableArray array];
    NSMutableArray *acts = [NSMutableArray array];
    NSInteger total = 0;
    for (int i = 0; i < kCropCount; i++) {
        if (cropsInv[i] <= 0) continue;
        NSInteger v = cropsInv[i] * cropSellUnitValueFor(kCrops[i].basePrice, quality[i]);
        total += v;
        [rows addObject:@{
            @"l": [NSString stringWithFormat:@"%@ ×%ld", kCrops[i].name, (long)cropsInv[i]],
            @"r": [NSString stringWithFormat:@"→ ¥%ld", (long)v],
            @"ok": @(YES),
        }];
        [acts addObject:@{@"act": @"sellCrop", @"idx": @(i)}];
    }
    for (int i = 0; i < kAnimalCount; i++) {
        if (goods[i] <= 0) continue;
        NSInteger v = goods[i] * kAnimals[i].productValue;
        total += v;
        [rows addObject:@{
            @"l": [NSString stringWithFormat:@"%@ ×%ld", kAnimals[i].product, (long)goods[i]],
            @"r": [NSString stringWithFormat:@"→ ¥%ld", (long)v],
            @"ok": @(YES),
        }];
        [acts addObject:@{@"act": @"sellGood", @"idx": @(i)}];
    }
    if (rows.count == 0) {
        [self closePanel];
        [self showToast:@"仓库是空的，没有可卖的东西"];
        return;
    }
    [rows addObject:@{@"l": @"全部出售", @"r": [NSString stringWithFormat:@"→ ¥%ld", (long)total],
                      @"ok": @(YES)}];
    [acts addObject:@{@"act": @"sellAll"}];
    [self showPanelKind:PHPanelSell title:@"出售仓库"
               subtitle:@"作物×品质倍率 + 名産品"
                   rows:rows actions:acts];
}

@end

// ============================================================================
// 主控制器：loadView 建 SKView，标题→游戏
// ============================================================================
@interface GameViewController : UIViewController
@end

@implementation GameViewController {
    SKView *skView;
}

- (void)loadView {
    CGRect b = [UIScreen mainScreen].bounds;
    skView = [[SKView alloc] initWithFrame:b];
    skView.backgroundColor = SKRGB(0.55, 0.82, 0.97);
    skView.multipleTouchEnabled = NO;
    self.view = skView;
    [self showTitle];
}

- (void)showTitle {
    TitleScene *t = [[TitleScene alloc] initWithSize:skView.bounds.size];
    __weak typeof(self) ws = self;
    t.startHandler = ^(BOOL fresh) {
        [ws startGameFresh:fresh];
    };
    [skView presentScene:t];
}

- (void)startGameFresh:(BOOL)fresh {
    GameScene *g = [[GameScene alloc] initWithSize:skView.bounds.size fresh:fresh];
    [skView presentScene:g transition:[SKTransition fadeWithDuration:0.35]];
}

- (BOOL)prefersStatusBarHidden {
    return YES;
}

@end

// ============================================================================
// AppDelegate + main()
// ============================================================================
@interface AppDelegate : UIResponder <UIApplicationDelegate>
@property (strong, nonatomic) UIWindow *window;
@end

@implementation AppDelegate

- (BOOL)application:(UIApplication *)application
didFinishLaunchingWithOptions:(NSDictionary *)launchOptions {
    self.window = [[UIWindow alloc] initWithFrame:[UIScreen mainScreen].bounds];
    self.window.rootViewController = [[GameViewController alloc] init];
    [self.window makeKeyAndVisible];
    return YES;
}

@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil,
                                 NSStringFromClass([AppDelegate class]));
    }
}
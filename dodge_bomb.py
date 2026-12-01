import math
import os
import random
import sys
import time

import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRect or 爆弾Rect
    戻り値：横方向・縦方向の真理値タプル（True：画面内／False：画面外）
    Rectオブジェクトのleft, right, top, bottomの値から画面内・外を判断する
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    こうかとんに爆弾が着弾した際に，画面をブラックアウトし，
    泣いているこうかとん画像と「Game Over」の文字列を5秒間表示させる
    引数 screen: 画面Surface
    戻り値: なし
    """
    black_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(black_img, (0, 0, 0), pg.Rect(0, 0, WIDTH, HEIGHT))
    black_img.set_alpha(230)
    screen.blit(black_img, [0, 0])

    fonto = pg.font.Font(None, 80)
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    screen.blit(txt, txt_rct)

    cry_k_img = pg.image.load("fig/8.png")
    cry_k_rct_l = cry_k_img.get_rect(center=(WIDTH // 2 - 200, HEIGHT // 2))
    cry_k_rct_r = cry_k_img.get_rect(center=(WIDTH // 2 + 200, HEIGHT // 2))
    screen.blit(cry_k_img, cry_k_rct_l)
    screen.blit(cry_k_img, cry_k_rct_r)

    pg.display.update()
    time.sleep(5)
    print("ゲームオーバー")


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    サイズの異なる爆弾Surfaceのリストと加速度のリストを生成して返す
    引数: なし
    戻り値: タプル（爆弾Surfaceのリスト, 加速度のリスト）
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量の合計値タプルをキー、対応する向きのこうかとん画像Surfaceを値とした辞書を返す
    引数: なし
    戻り値: 移動量タプルとこうかとん画像Surfaceの辞書
    """
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    left_dict = {
        (0, 0): kk_img,
        (-5, 0): kk_img,
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 1.0),
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 1.0),
    }

    # 右向きと上下の向きは、左右反転した画像から作成します
    kk_img = pg.transform.flip(kk_img, True, False)
    right_dict = {
        (+5, 0): kk_img,
        (+5, -5): pg.transform.rotozoom(kk_img, 45, 1.0),
        (+5, +5): pg.transform.rotozoom(kk_img, -45, 1.0),
        (0, -5): pg.transform.rotozoom(kk_img, 90, 1.0),
        (0, +5): pg.transform.rotozoom(kk_img, -90, 1.0),
    }
    return left_dict | right_dict


def calc_orientation(
    org: pg.Rect,
    dst: pg.Rect,
    current_xy: tuple[float, float],
) -> tuple[float, float]:
    """
    orgから見てdstがある方向への速度ベクトル（ノルム√50）を計算して返す
    ただし距離が300未満の場合は慣性としてcurrent_xyをそのまま返す
    引数 org: 爆弾Rect
    引数 dst: こうかとんRect
    引数 current_xy: 現在の速度ベクトル(vx, vy)
    戻り値: 次の速度ベクトル(vx, vy)
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx ** 2 + dy ** 2)
    if norm < 300:
        return current_xy
    scale = math.sqrt(50) / norm
    return dx * scale, dy * scale


def main() -> None:
    """
    ゲームを初期化し、メインループを実行する
    引数: なし
    戻り値: なし（ウィンドウを閉じるか、爆弾に衝突すると終了する）
    """
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    clock = pg.time.Clock()
    tmr = 0

    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()
    bb_rct.centerx = random.randint(10, WIDTH - 10)
    bb_rct.centery = random.randint(10, HEIGHT - 10)
    vx, vy = +5, +5
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        screen.blit(bg_img, [0, 0])
        if kk_rct.colliderect(bb_rct):
            gameover(screen)
            return

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        kk_img = kk_imgs[tuple(sum_mv)]
        screen.blit(kk_img, kk_rct)

        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        # 500フレームごとに爆弾を拡大・加速します（最大10段階）
        idx = min(tmr // 500, 9)
        avx = vx * bb_accs[idx]
        avy = vy * bb_accs[idx]
        bb_img = bb_imgs[idx]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height
        bb_rct.move_ip(avx, avy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:
            vx *= -1
        if not tate:
            vy *= -1
        screen.blit(bb_img, bb_rct)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()

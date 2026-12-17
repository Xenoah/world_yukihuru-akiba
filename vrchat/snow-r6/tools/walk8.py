"""Record a silent r8 street reel from native WebGL frames. Requires ffmpeg and ffprobe.

Example: python -B tools/walk8.py --out reel
The player covers a short, level path within each shot. Hard cuts separate
districts. Simulation time advances one frame per step, even on software GL.
Keep ATTRIBUTION.md with the movie when sharing.
"""
import argparse
from hashlib import sha256
import io
import json
import math
import subprocess
import time

from PIL import Image, ImageStat

from compare8 import (VIEWS, arguments, near_people, open_world, read_frame,
                      render, scene_state, session, write)


# Physical start and end east/north coordinates, start time, and gaze travel
# relative to that view's fixed aim. No image-space compositing or interpolation.
PATHS = {
    'North': ((4.7, -23.7), (5.1, -20.3), 17.45, (2., 0., 1.4)),
    'Arcade': ((10.4, -8.1), (9.6, -4.7), 12., (0., 1.5, 1.1)),
    'East': ((2.9, 49.3), (3.1, 52.7), 14., (.2, 1.8, -1.2)),
    'Junction': ((16.5, 31.1), (13.5, 32.9), 12., (-.4, 1., -.7)),
    'Hobby': ((74.7, -6.73), (71.3, -6.67), 12., (-1.4, 0., 1.4)),
    'Towers': ((16.2, 40.3), (15.8, 43.7), 12., (.5, 1.5, .7)),
    'Junk': ((-73.8, 177.43), (-73.6, 180.83), 12., (.4, 1., -.85)),
    'Boulevard': ((115.85, -7.45), (112.7, -7.2), 17., (.3, 2.4, .35)),
    'EastNear': ((15.8, 52.3), (16.2, 55.7), 13., (0., 1.7, -.5)),
    'Structure': ((6.5, -8.6), (5.5, -5.4), 14., (-.3, 1., 1.5)),
    'Approach': ((16., 137.), (16.5, 140.6), 14., (2.6, 0., 1.4)),
}


def verify_path(page, name):
    """Check the whole line segment independently of the movie frame rate."""
    start, end = PATHS[name][:2]
    steps = math.ceil(math.dist(start, end)/.05)
    return page.evaluate("""([a,b,n])=>{
        let z=0, low=Infinity, high=-Infinity;
        for(let k=0;k<=n;k++){
            const [x,y]=a.map((v,i)=>v+(b[i]-v)*k/n);
            z=check(x,y,z);
            if(!Number.isFinite(z))throw Error('Blocked path at '+[x,y]);
            low=Math.min(low,z);high=Math.max(high,z);
        }
        return {start:a,end:b,checks:n+1,min_floor:low,max_floor:high};
    }""", [start, end, steps])


def camera(name, n, frames, fps):
    start, end, t, pan = PATHS[name]
    f = n / frames
    return ([a+(b-a)*f for a, b in zip(start, end)],
            [a+d*(f-.5) for a, d in zip(VIEWS[name][1], pan)], t+n/fps)


def main():
    parser = arguments(argparse.ArgumentParser(description=__doc__))
    parser.add_argument('--views', nargs='+', choices=list(PATHS),
                        default=['Hobby', 'Arcade', 'North', 'East', 'Approach', 'Junk'])
    parser.add_argument('--width', type=int, choices=[800, 960, 1280, 1600, 1920], default=960)
    parser.add_argument('--fps', type=int, default=24)
    parser.add_argument('--seconds', type=float, default=1.75, help='Seconds per shot')
    args = parser.parse_args()
    w, fps = args.width, args.fps
    count = round(args.seconds*fps)
    if fps < 1 or count < 2:
        parser.error('Each shot requires at least two frames and a positive frame rate')
    dest = args.out/'Walk-r8.mp4'
    path = args.out/'walk.json'
    t0 = time.monotonic()
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', str(fps),
           '-c:v', 'png', '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-crf', '17',
           '-preset', 'fast', '-threads', '2', '-vf', 'scale=out_color_matrix=bt709',
           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dest)]
    report = dict(size=[w, w*9//16], fps=fps, frames_per_shot=count, shots=[])
    with session(args, report, path) as (browser, url):
        page = open_world(browser, url, w, 'r8', report)
        report['paths'] = {name: verify_path(page, name) for name in args.views}
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for name in args.views:
                shot = dict(view=name, samples=[], frames=[], min_body_m=1e4)
                report['shots'].append(shot)
                for n in range(count):
                    view = camera(name, n, count, fps)
                    state = render(page, view)
                    shot['min_body_m'] = min(shot['min_body_m'], *(a['dist'] for a in state['actors']))
                    assert not near_people(state), (name, n, near_people(state))
                    raw = read_frame(page, False)
                    if n in (0, count//2, count-1):
                        image = Image.open(io.BytesIO(raw)).convert('RGB')
                        assert list(image.size) == report['size'] and sum(ImageStat.Stat(image).stddev) > 20
                        shot['samples'].append(dict(frame=n, pose=state['pose'], seconds=view[2],
                                                    draw=state['draw'], state_sha256=scene_state(state)))
                    shot['frames'].append(sha256(raw).hexdigest())
                    encoder.stdin.write(raw)
                    if n == 0 or (n+1) % 10 == 0:
                        print(round(time.monotonic()-t0, 2), name, n+1, '/', count, flush=True)
                assert len(set(shot['frames'])) == count
                write(report, path)
            encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError('Video encoding failed')
        page.close()
        stream = json.loads(subprocess.check_output(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries',
             'stream=width,height,duration,nb_read_frames,codec_name', '-of', 'json', str(dest)]))['streams'][0]
        assert [stream['width'], stream['height']] == report['size']
        assert int(stream['nb_read_frames']) == len(args.views)*count
        assert math.isclose(float(stream['duration']), count*len(args.views)/fps, abs_tol=.001)
        report.update(decoded=stream, bytes=dest.stat().st_size, sha256=sha256(dest.read_bytes()).hexdigest())
    print('PASS', dest, stream, flush=True)


if __name__ == '__main__':
    main()

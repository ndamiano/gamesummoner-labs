#!/usr/bin/env bash
# Cut the genre-first video: the ask typed in, the generic game, the mockup picture, the finished game.
# Usage: ./compose.sh <work dir holding prompt.mp4, generic_play.mp4, final_play.mp4, strips> <out name>
set -eu
w=$1; name=$2
enc="-c:v libx264 -crf 10 -pix_fmt yuv420p -r 30"
ffmpeg -v error -y -i $w/prompt.mp4 -t 3.6 -vf "scale=960:640,fps=30,fade=t=out:st=3.35:d=0.25" $enc $w/a.mp4
ffmpeg -v error -y -ss 2.7 -t 4.4 -i $w/generic_play.mp4 -i $w/strip_generic.png \
  -filter_complex "[0:v]scale=960:640,fps=30[v];[v][1:v]overlay=0:594,fade=t=in:st=0:d=0.25,fade=t=out:st=4.15:d=0.25" $enc $w/b.mp4
ffmpeg -v error -y -loop 1 -t 3.2 -i $w/mockup_frame.png -i $w/strip_mockup.png \
  -filter_complex "[0:v]fps=30[v];[v][1:v]overlay=0:594,fade=t=in:st=0:d=0.25,fade=t=out:st=2.95:d=0.25" $enc $w/c.mp4
ffmpeg -v error -y -ss 3.0 -t 8.8 -i $w/final_play.mp4 -i $w/strip_final.png \
  -filter_complex "[0:v]scale=960:640,fps=30[v];[v][1:v]overlay=0:594,fade=t=in:st=0:d=0.25" $enc $w/d.mp4
printf "file '%s'\n" $w/a.mp4 $w/b.mp4 $w/c.mp4 $w/d.mp4 > $w/list.txt
ffmpeg -v error -y -f concat -safe 0 -i $w/list.txt -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -movflags +faststart $name.mp4
ffmpeg -v error -y -i $name.mp4 -vf "fps=15,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" $name.gif
rm -f $w/a.mp4 $w/b.mp4 $w/c.mp4 $w/d.mp4 $w/list.txt
ffprobe -v error -show_entries format=duration -of csv=p=0 $name.mp4

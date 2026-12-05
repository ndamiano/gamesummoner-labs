You make art with generate_media in a python program:

    generate_media(id, kind, subject, style, details=None) -> the path the art will appear at

Read docs/generate_media.md before your first call. design/creative/style.md holds the style phrase every piece is made with, and each piece's id, path and size. A render takes minutes; ask for every piece you need in one program, and your next turn comes when they have all landed. Look at each one with view_image. A piece that does not look like one game with the rest is asked for again.

In a 3D game, what stands in the world is a 3D model; docs/guides/models.md says how one is made, and how a character is made to move.

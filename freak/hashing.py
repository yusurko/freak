from PIL import Image, ImageOps
import re
import warnings
from functools import reduce

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    warnings.warn('pillow_heif not installed, .heic file format not supported')

DHASH_EXP_RE = r'([a-f0-9]{16})(?:-([a-f0-9]{16}))?'


# dhash object
class Dhash(object):
    def __init__(self, val):
        mo = re.match(DHASH_EXP_RE, val)
        if not mo:
            raise ValueError('Not a valid dhash')
        dpart, cpart = mo.group(1), mo.group(2)
        self._d = dpart
        self._c = cpart
    def __hash__(self):
        return hash((self._d, self._c))
    def __str__(self):
        if self._c:
            return self._d + '-' + self._c
        else:
            return self._d
    def __repr__(self):
        return '{}({!r})'.format(self.__class__.__name__, str(self))
    def __eq__(self, other):
        return self._d == other._d and self._c == other._c
    def same_d(self, other):
        return self._d == other._d
    def __lt__(self, other):
        return self._d < other._d
    @property
    def diff(self):
        return self._d
    @property
    def color(self):
        return self._c
    def bw(self):
        return self.__class__(self._d)



# image hash helpers and stuff

def _pixel(q):
    '''Workaround for BW images'''
    if isinstance(q, int):
        return q, q, q
    return q

def compress_bytes(arr):
    '''
    Convert an array of integers into a hex sequence.
    Positive numbers get 1; everything else 0.
    '''
    return '{{:0{}x}}'.format(len(arr) // 4).format(reduce(lambda a, b: a*2+b,
        [a > 0 for a in arr], 0))

def _dhash(im):
    '''
    Differential hash of a 9x8 image.
    '''
    return compress_bytes([im.getpixel((a+1,b)) - im.getpixel((a,b)) for a in range(8) for b in range(8)])


def _dhash_color(im: Image):
    '''
    Differential hash of a 9x8 image, color by color.
    '''
    l = []
    for i in range(64):
        a, b = divmod(i, 8)
        p1 = _pixel(im.getpixel((a,b)))
        p2 = _pixel(im.getpixel((a+1,b)))
        l.append(p1[i % 3] * 2 - p2[(i+1) % 3] - p2[(i+2) % 3])
    return compress_bytes(l)

def full_hash(im: Image, donly=False):
    '''
    Main hash function.
    Takes a image file, shrinks its content to a 9x8 square, then computes
    a hash of its contents.
    Both differential and color hashes are computed.
    If donly is True, only differential one is.
    The differential part is separated by the color part with a hyphen.
    '''
    im_mini = im.resize((9,8))
    im_mbw = ImageOps.grayscale(im_mini)
    h = _dhash(im_mbw)
    if not donly:
        h += '-'
        h += _dhash_color(im_mini)
    return Dhash(h)

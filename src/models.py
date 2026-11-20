"""A/B modelleri (ConvLSTM) ve ek karşılaştırma modelleri (U-Net, hücre bazında MLP).

Girdi x: (B, 12, 6, H, W)  → çıktı: (B, 3, H, W), standartlaştırılmış hız.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from .config import HORIZON, IN_STEPS

IN_CH = 6


class ConvLSTMCell(nn.Module):
    def __init__(self, cin, hid, k=3):
        super().__init__()
        self.hid = hid
        self.conv = nn.Conv2d(cin + hid, 4 * hid, k, padding=k // 2)

    def forward(self, x, state):
        h, c = state
        i, f, o, g = torch.chunk(self.conv(torch.cat([x, h], 1)), 4, 1)
        c = torch.sigmoid(f) * c + torch.sigmoid(i) * torch.tanh(g)
        h = torch.sigmoid(o) * torch.tanh(c)
        return h, c


class ConvLSTMNet(nn.Module):
    """Gömme Conv2d → 2 × ConvLSTM → evrişimli başlık (3 ufuk birden)."""

    def __init__(self, hidden=32, stem=16, dropout=0.0):
        super().__init__()
        self.stem = nn.Sequential(nn.Conv2d(IN_CH, stem, 3, padding=1), nn.ReLU())
        self.cell1 = ConvLSTMCell(stem, hidden)
        self.cell2 = ConvLSTMCell(hidden, hidden)
        self.drop = nn.Dropout2d(dropout)
        self.hidden = hidden
        self.head = self._make_head()

    def _make_head(self):
        return nn.Sequential(nn.Conv2d(self.hidden, self.hidden, 3, padding=1), nn.ReLU(),
                             nn.Conv2d(self.hidden, HORIZON, 1))

    def reset_head(self):
        self.head = self._make_head().to(next(self.parameters()).device)

    def body_parameters(self):
        return [p for n, p in self.named_parameters() if not n.startswith("head.")]

    def head_parameters(self):
        return list(self.head.parameters())

    def forward(self, x):
        B, T, C, H, W = x.shape
        z = x.new_zeros(B, self.hidden, H, W)
        s1, s2 = (z, z), (z, z)
        for t in range(T):
            e = self.stem(x[:, t])
            s1 = self.cell1(e, s1)
            s2 = self.cell2(s1[0], s2)
        return self.head(self.drop(s2[0]))


class _Block(nn.Sequential):
    def __init__(self, cin, cout):
        super().__init__(nn.Conv2d(cin, cout, 3, padding=1), nn.BatchNorm2d(cout), nn.ReLU(),
                         nn.Conv2d(cout, cout, 3, padding=1), nn.BatchNorm2d(cout), nn.ReLU())


class UNet(nn.Module):
    """12 kare kanal olarak yığılır (12·6 = 72 kanal); iki seviyeli küçük U-Net."""

    def __init__(self, base=32):
        super().__init__()
        cin = IN_STEPS * IN_CH
        self.e1, self.e2, self.mid = _Block(cin, base), _Block(base, 2 * base), _Block(2 * base, 4 * base)
        self.u2, self.d2 = nn.ConvTranspose2d(4 * base, 2 * base, 2, 2), _Block(4 * base, 2 * base)
        self.u1, self.d1 = nn.ConvTranspose2d(2 * base, base, 2, 2), _Block(2 * base, base)
        self.out = nn.Conv2d(base, HORIZON, 1)

    def forward(self, x):
        B, T, C, H, W = x.shape
        x = x.reshape(B, T * C, H, W)
        ph, pw = (-H) % 4, (-W) % 4
        x = F.pad(x, (0, pw, 0, ph))
        a = self.e1(x)
        b = self.e2(F.max_pool2d(a, 2))
        m = self.mid(F.max_pool2d(b, 2))
        d = self.d2(torch.cat([self.u2(m), b], 1))
        d = self.d1(torch.cat([self.u1(d), a], 1))
        return self.out(d)[:, :, :H, :W]


class CellMLP(nn.Module):
    """Her hücreye aynı MLP: 1×1 evrişimler = hücre bazında tam bağlı katmanlar."""

    def __init__(self, hidden=64):
        super().__init__()
        cin = IN_STEPS * IN_CH
        self.net = nn.Sequential(nn.Conv2d(cin, hidden, 1), nn.ReLU(), nn.Conv2d(hidden, hidden, 1),
                                 nn.ReLU(), nn.Conv2d(hidden, HORIZON, 1))

    def forward(self, x):
        B, T, C, H, W = x.shape
        return self.net(x.reshape(B, T * C, H, W))


def build_model(name, cfg):
    if name == "convlstm":
        return ConvLSTMNet(hidden=cfg.hidden, dropout=cfg.dropout)
    if name == "unet":
        return UNet()
    if name == "mlp":
        return CellMLP()
    raise ValueError(name)


def count_params(model, trainable_only=False):
    return sum(p.numel() for p in model.parameters() if p.requires_grad or not trainable_only)

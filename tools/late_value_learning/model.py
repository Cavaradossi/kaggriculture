from __future__ import annotations

import torch
from torch import nn


def pooled(x, mask):
    mean = (x * mask[..., None]).sum(1) / mask.sum(1, keepdim=True).clamp_min(1)
    maximum = x.masked_fill(~mask[..., None], -torch.inf).max(1).values
    maximum = torch.where(mask.any(1, keepdim=True), maximum, torch.zeros_like(maximum))
    return torch.cat([mean, maximum], -1)


class ValueModel(nn.Module):
    def __init__(self, history=False, dropout=.1):
        super().__init__()
        self.use_history = history
        def encoder(n, width, out):
            return nn.Sequential(nn.Linear(n, width), nn.SiLU(), nn.Linear(width, out), nn.SiLU())
        self.tile = encoder(34, 32, 16)
        self.unit = encoder(4, 16, 8)
        self.bag = encoder(16, 16, 8)
        if history:
            self.gru = nn.GRU(26, 16, batch_first=True)
        width = 171 if history else 155
        self.head = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 64), nn.SiLU(),
                                  nn.Dropout(dropout), nn.Linear(64, 32), nn.SiLU(), nn.Linear(32, 1))
        self.reset_parameters()

    def reset_parameters(self):
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                nn.init.zeros_(module.bias)
            elif isinstance(module, nn.LayerNorm):
                nn.init.ones_(module.weight)
                nn.init.zeros_(module.bias)
        if self.use_history:
            for name, parameter in self.gru.named_parameters():
                if 'bias' in name:
                    nn.init.zeros_(parameter)
                else:
                    for gate in parameter.chunk(3, 0):
                        (nn.init.orthogonal_ if 'weight_hh' in name else nn.init.xavier_uniform_)(gate)

    def forward(self, batch):
        tile = self.tile(batch['tiles']).mean(2).flatten(1)
        parts = [batch['global_'], tile]
        for key in ('own_units', 'opp_units'):
            parts.append(pooled(self.unit(batch[key]), batch[key+'_mask']))
        parts.append(pooled(self.bag(batch['bags']), batch['bags_mask']))
        if self.use_history:
            _, hidden = self.gru(batch['history'])
            parts.append(hidden[-1])
        return self.head(torch.cat(parts, -1)).squeeze(-1)


def optimizer(model, lr=3e-4, weight_decay=1e-4):
    decay, no_decay = [], []
    for name, p in model.named_parameters():
        (no_decay if p.ndim == 1 or 'bias' in name else decay).append(p)
    return torch.optim.AdamW([{'params': decay, 'weight_decay': weight_decay},
                              {'params': no_decay, 'weight_decay': 0}],
                             lr=lr, betas=(.9, .999), eps=1e-8, amsgrad=False, foreach=False, fused=False)

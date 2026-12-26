"""Shared OFDM-ISAC definitions from the validated Phase 4 reference notebook."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import uniform_filter
from scipy.special import ndtr
from scipy.stats import binom

C_M_S = 299_792_458.0
FC_HZ = 28e9
DELTA_F_HZ = 120e3
N_SUBCARRIERS, N_SYMBOLS, CP_SAMPLES = 512, 256, 128
SAMPLE_RATE_HZ = N_SUBCARRIERS * DELTA_F_HZ
T_SYM_S = (N_SUBCARRIERS + CP_SAMPLES) / SAMPLE_RATE_HZ
WAVELENGTH_M = C_M_S / FC_HZ
DELTA_R_M = C_M_S / (2 * N_SUBCARRIERS * DELTA_F_HZ)
DELTA_V_M_S = WAVELENGTH_M / (2 * N_SYMBOLS * T_SYM_S)
RANGE_M = DELTA_R_M * np.arange(N_SUBCARRIERS)
VELOCITY_M_S = DELTA_V_M_S * (np.arange(N_SYMBOLS) - N_SYMBOLS // 2)
ALPHA = np.exp(0.3j)
P_FA_DESIGN = 1e-4
TRAIN_HALF_WIDTH, GUARD_HALF_WIDTH = 5, 2
N_TRAIN = (2 * TRAIN_HALF_WIDTH + 1)**2 - (2 * GUARD_HALF_WIDTH + 1)**2
CFAR_SCALE = N_TRAIN * (P_FA_DESIGN ** (-1 / N_TRAIN) - 1)
ROOT_SEED = 20261219
N_TRIALS = 120
SPECTRAL_EFFICIENCY = 2 * N_SUBCARRIERS / (N_SUBCARRIERS + CP_SAMPLES)
ATOL = 1e-12


def qpsk_map(bits):
    return ((1 - 2 * bits[..., 0]) + 1j * (1 - 2 * bits[..., 1])) / np.sqrt(2)


def qpsk_decide(rx_grid):
    return np.stack((rx_grid.real < 0, rx_grid.imag < 0), axis=-1)


def ofdm_transmit(tx_grid):
    useful = np.fft.ifft(tx_grid, axis=0, norm="ortho")
    return np.concatenate((useful[-CP_SAMPLES:], useful), axis=0)


def ofdm_receive(rx_frame):
    return np.fft.fft(rx_frame[CP_SAMPLES:], axis=0, norm="ortho")


def echo_response(range_m, velocity_m_s):
    delay_s = 2 * range_m / C_M_S
    doppler_hz = 2 * velocity_m_s / WAVELENGTH_M
    delay_phase = np.exp(-2j * np.pi * np.arange(N_SUBCARRIERS) * DELTA_F_HZ * delay_s)
    doppler_phase = np.exp(2j * np.pi * np.arange(N_SYMBOLS) * T_SYM_S * doppler_hz)
    return ALPHA * delay_phase[:, None] * doppler_phase[None, :]


def range_doppler_power(rx_sensing_grid, tx_grid):
    delay_domain = np.fft.ifft(rx_sensing_grid / tx_grid, axis=0, norm="ortho")
    rd = np.fft.fftshift(np.fft.fft(delay_domain, axis=1, norm="ortho"), axes=1)
    return np.abs(rd)**2


def cfar_detections(power):
    # As in Phase 3, subtract the guard/CUT box sum from the outer box sum.
    outer_width = 2 * TRAIN_HALF_WIDTH + 1
    inner_width = 2 * GUARD_HALF_WIDTH + 1
    outer_sum = uniform_filter(power, size=outer_width, mode="constant") * outer_width**2
    inner_sum = uniform_filter(power, size=inner_width, mode="constant") * inner_width**2
    interior = np.s_[TRAIN_HALF_WIDTH:-TRAIN_HALF_WIDTH, TRAIN_HALF_WIDTH:-TRAIN_HALF_WIDTH]
    threshold = CFAR_SCALE * (outer_sum[interior] - inner_sum[interior]) / N_TRAIN
    detected = np.zeros(power.shape, dtype=bool)
    detected[interior] = power[interior] > threshold
    return detected


def complex_noise(rng, shape):
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)


def peak_index(power):
    return np.unravel_index(np.argmax(power), power.shape)

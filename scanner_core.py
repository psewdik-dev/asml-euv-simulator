import numpy as np
from dataclasses import dataclass
from scipy.ndimage import distance_transform_edt


@dataclass
class ScannerConfig:
    shots: int = 50_000
    max_source_power_w: float = 250.0
    pre_tol_um: float = 2.5
    main_tol_um: float = 10.0
    beam_waist_um: float = 4.0
    num_mirrors: int = 11
    mirror_reflectivity: float = 0.70
    grid_size: int = 256
    pupil_radius: int = 28
    resist_threshold: float = 0.35
    nominal_wafer_power_w: float = 4.6
    nm_per_pixel: float = 2.0


@dataclass
class OpticalSystemConfig:
    name: str
    na: float
    anamorphic_ratio: float       # 1.0 для NXE (4x/4x), 2.0 для EXE:5000 (4x/8x)
    central_obscuration: float    # 0.0 для NXE, ~0.25 для EXE:5000
    grid_size: int = 512
    nm_per_pixel: float = 0.5
    resist_threshold: float = 0.32


def calculate_epe(target_mask: np.ndarray, printed_resist: np.ndarray, nm_per_pixel: float = 2.0) -> float:
    """Рассчитывает Edge Placement Error (EPE) — среднюю ошибку размещения края (в нм)."""
    target_edge = (target_mask ^ np.roll(target_mask, 1, axis=0)) | (target_mask ^ np.roll(target_mask, 1, axis=1))
    resist_edge = (printed_resist ^ np.roll(printed_resist, 1, axis=0)) | (printed_resist ^ np.roll(printed_resist, 1, axis=1))

    if not np.any(resist_edge):
        return 999.0

    dist_map = distance_transform_edt(~target_edge)
    return float(np.mean(dist_map[resist_edge]) * nm_per_pixel)


class EUVSource:
    """Генератор EUV-плазмы (LPP): 50 кГц, Pre-pulse + Main pulse, PI-стабилизация."""
    def __init__(self, config: ScannerConfig):
        self.cfg = config

    def simulate_burst(self, jitter_std_um: float = 1.1) -> float:
        t = np.linspace(0, 1.0, self.cfg.shots)
        noise_x = np.random.normal(0, jitter_std_um, self.cfg.shots)
        noise_y = np.random.normal(0, jitter_std_um, self.cfg.shots)

        drift_x = 1.8 * np.sin(2 * np.pi * 2 * t) + 1.5 * t
        drift_y = 1.5 * np.cos(2 * np.pi * 1.5 * t) - 1.0 * t

        corr_x, corr_y = np.zeros(self.cfg.shots), np.zeros(self.cfg.shots)
        int_x, int_y = 0.0, 0.0
        Kp, Ki = 0.05, 0.01

        for i in range(1, self.cfg.shots):
            err_x, err_y = drift_x[i - 1] - corr_x[i - 1], drift_y[i - 1] - corr_y[i - 1]
            int_x += err_x
            int_y += err_y
            corr_x[i] = Kp * err_x + Ki * int_x
            corr_y[i] = Kp * err_y + Ki * int_y

        pre_x = noise_x + drift_x - corr_x
        pre_y = noise_y + drift_y - corr_y
        pre_hits = np.hypot(pre_x, pre_y) <= self.cfg.pre_tol_um

        main_x = pre_x + np.random.normal(0, 0.8, self.cfg.shots)
        main_y = pre_y + np.random.normal(0, 0.8, self.cfg.shots)
        main_dist = np.hypot(main_x, main_y)

        euv_success = pre_hits & (main_dist <= self.cfg.main_tol_um)
        power_per_shot = np.where(
            euv_success,
            self.cfg.max_source_power_w * np.exp(-2 * (main_dist ** 2) / (self.cfg.beam_waist_um ** 2)),
            0.0
        )
        return float(np.mean(power_per_shot))


class BraggOptics:
    """Многослойные Mo/Si зеркала Брэгга."""
    def __init__(self, config: ScannerConfig):
        self.cfg = config

    def transmit(self, input_power_w: float) -> float:
        return input_power_w * (self.cfg.mirror_reflectivity ** self.cfg.num_mirrors)


class TwinscanStage:
    """Двухступенчатый стол с активной Z-компенсацией рельефа пластины."""
    def __init__(self, scan_steps: int = 200):
        self.scan_pos = np.linspace(0, 300, scan_steps)

    def get_residual_defocus_nm(self, stage_noise_nm: float = 1.5) -> float:
        topography = 12 * np.cos(self.scan_pos / 25.0) - 6 * np.sin(self.scan_pos / 10.0)
        z_compensation = topography + np.random.normal(0, stage_noise_nm, len(self.scan_pos))
        return float(np.max(np.abs(topography - z_compensation)))


class ProjectionLens:
    """Проекционная оптика NXE (0.33 NA): 2D FFT дифракция и фазовый дефокус."""
    def __init__(self, config: ScannerConfig):
        self.cfg = config
        N = self.cfg.grid_size
        Y, X = np.ogrid[:N, :N]
        center = N // 2
        self.r_sq = ((X - center) ** 2 + (Y - center) ** 2) / (self.cfg.pupil_radius ** 2)
        self.aperture = self.r_sq <= 1.0

    def expose(self, mask: np.ndarray, defocus_nm: float, wafer_power_w: float) -> tuple[np.ndarray, np.ndarray]:
        fft_mask = np.fft.fftshift(np.fft.fft2(mask))
        defocus_phase = np.exp(1j * 0.65 * defocus_nm * self.r_sq)
        pupil_function = self.aperture * defocus_phase

        aerial_img = np.abs(np.fft.ifft2(np.fft.ifftshift(fft_mask * pupil_function))) ** 2
        scaled_intensity = aerial_img * (wafer_power_w / self.cfg.nominal_wafer_power_w)
        resist_binary = (scaled_intensity > self.cfg.resist_threshold).astype(bool)
        return scaled_intensity, resist_binary


class AdvancedProjectionLens:
    """Оптика следующего поколения с поддержкой High-NA (0.55) и анаморфного зрачка."""
    def __init__(self, cfg: OpticalSystemConfig):
        self.cfg = cfg
        N = cfg.grid_size
        Y, X = np.ogrid[:N, :N]
        center = N // 2

        freq_step = 1.0 / (N * cfg.nm_per_pixel)
        fx = (X - center) * freq_step
        fy = (Y - center) * freq_step

        f_cutoff = cfg.na / 13.5  # lambda = 13.5 нм
        rho_sq = (fx / f_cutoff) ** 2 + (fy / (f_cutoff / cfg.anamorphic_ratio)) ** 2

        self.aperture = (rho_sq <= 1.0) & (rho_sq >= (cfg.central_obscuration ** 2))
        self.rho_sq = rho_sq

    def expose(self, mask: np.ndarray, defocus_nm: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
        fft_mask = np.fft.fftshift(np.fft.fft2(mask))
        defocus_coeff = 2.2 * (self.cfg.na / 0.33) ** 2
        defocus_phase = np.exp(1j * defocus_coeff * defocus_nm * self.rho_sq)

        aerial_img = np.abs(np.fft.ifft2(np.fft.ifftshift(fft_mask * self.aperture * defocus_phase))) ** 2
        aerial_img = aerial_img / np.max(aerial_img) * 0.85
        resist = (aerial_img > self.cfg.resist_threshold).astype(bool)
        return aerial_img, resist


class ASMLScanner:
    """Цифровой двойник EUV-сканера ASML."""
    def __init__(self, config: ScannerConfig = ScannerConfig()):
        self.cfg = config
        self.source = EUVSource(config)
        self.optics = BraggOptics(config)
        self.stage = TwinscanStage()
        self.lens = ProjectionLens(config)
        self.mask_raw, self.mask_opc = self._build_masks()

    def _build_masks(self) -> tuple[np.ndarray, np.ndarray]:
        N = self.cfg.grid_size
        raw = np.zeros((N, N), dtype=bool)
        raw[50:200, 60:90] = True
        raw[170:200, 60:140] = True
        raw[50:200, 160:190] = True
        raw[50:80, 120:190] = True

        opc = raw.copy()
        serifs = [
            (42, 52, 52, 62), (42, 52, 88, 98), (198, 208, 52, 62),
            (162, 172, 138, 148), (198, 208, 138, 148), (42, 52, 112, 122),
            (78, 88, 112, 122), (42, 52, 188, 198), (198, 208, 152, 162),
            (198, 208, 188, 198)
        ]
        for y1, y2, x1, x2 in serifs:
            opc[y1:y2, x1:x2] = True
        return raw, opc

    def run_exposure(self, use_opc: bool = True, override_defocus: float = None, override_power: float = None) -> dict:
        if override_power is not None:
            wafer_w = override_power
        else:
            source_w = self.source.simulate_burst()
            wafer_w = self.optics.transmit(source_w)

        defocus = override_defocus if override_defocus is not None else self.stage.get_residual_defocus_nm()
        active_mask = self.mask_opc if use_opc else self.mask_raw
        aerial, resist = self.lens.expose(active_mask, defocus, wafer_w)
        epe_nm = calculate_epe(self.mask_raw, resist, self.cfg.nm_per_pixel)

        return {
            "aerial": aerial,
            "resist": resist,
            "wafer_power": wafer_w,
            "defocus": defocus,
            "epe_nm": epe_nm
        }

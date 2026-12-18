import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, CheckButtons
from scanner_core import (
    ASMLScanner,
    OpticalSystemConfig,
    AdvancedProjectionLens
)


def run_interactive_dashboard():
    """Режим 1: Интерактивный дашборд с управлением расфокусом, мощностью и OPC."""
    scanner = ASMLScanner()
    init_res = scanner.run_exposure(use_opc=True, override_defocus=0.0, override_power=4.6)

    fig, (ax_mask, ax_wafer) = plt.subplots(1, 2, figsize=(13, 7))
    plt.subplots_adjust(bottom=0.25)

    im_mask = ax_mask.imshow(scanner.mask_opc, cmap='gray')
    ax_mask.set_title("Фотошаблон (Маска)", fontsize=12)
    ax_mask.axis('off')

    ax_wafer.imshow(init_res["aerial"], cmap='inferno', vmin=0, vmax=1.2)
    ax_wafer.contour(scanner.mask_raw, levels=[0.5], colors='white', linestyles='--', linewidths=1, alpha=0.7)
    ax_wafer.contour(init_res["resist"], levels=[0.5], colors='limegreen', linewidths=2)
    ax_wafer.set_title(
        f"Кремниевая пластина | EPE: {init_res['epe_nm']:.2f} нм\n"
        f"Мощность: {init_res['wafer_power']:.2f} Вт | Расфокус: {init_res['defocus']:.1f} нм",
        fontsize=11
    )
    ax_wafer.axis('off')

    ax_defocus = plt.axes([0.25, 0.12, 0.55, 0.03])
    ax_power = plt.axes([0.25, 0.07, 0.55, 0.03])
    ax_check = plt.axes([0.05, 0.07, 0.15, 0.08])

    slider_defocus = Slider(ax_defocus, 'Расфокус Z (нм)', -15.0, 15.0, valinit=0.0, valstep=0.5)
    slider_power = Slider(ax_power, 'Мощность EUV (Вт)', 2.0, 7.0, valinit=4.6, valstep=0.1)
    check_opc = CheckButtons(ax_check, ['Включить OPC'], [True])

    def update(val):
        use_opc = check_opc.get_status()[0]
        defocus_val = slider_defocus.val
        power_val = slider_power.val

        res = scanner.run_exposure(use_opc=use_opc, override_defocus=defocus_val, override_power=power_val)
        im_mask.set_data(scanner.mask_opc if use_opc else scanner.mask_raw)

        ax_wafer.clear()
        ax_wafer.imshow(res["aerial"], cmap='inferno', vmin=0, vmax=1.2)
        ax_wafer.contour(scanner.mask_raw, levels=[0.5], colors='white', linestyles='--', linewidths=1, alpha=0.7)

        if np.any(res["resist"]):
            ax_wafer.contour(res["resist"], levels=[0.5], colors='limegreen', linewidths=2)

        ax_wafer.set_title(
            f"Кремниевая пластина | EPE: {res['epe_nm']:.2f} нм\n"
            f"Мощность: {power_val:.2f} Вт | Расфокус: {defocus_val:.1f} нм",
            fontsize=11
        )
        ax_wafer.axis('off')
        fig.canvas.draw_idle()

    slider_defocus.on_changed(update)
    slider_power.on_changed(update)
    check_opc.on_clicked(update)
    plt.show()


def run_bossung_analysis():
    """Режим 2: Построение кривых Боссунга (Bossung Plot) и расчет окна процесса."""
    scanner = ASMLScanner()
    defocus_values = np.linspace(-14.0, 14.0, 57)
    power_levels = [3.6, 4.1, 4.6, 5.1, 5.6]
    target_cd_nm = 60.0

    results = {}
    for pwr in power_levels:
        cd_curve = []
        for df in defocus_values:
            res = scanner.run_exposure(use_opc=True, override_defocus=df, override_power=pwr)
            width_px = np.sum(res["resist"][125, 40:110])
            cd_curve.append(width_px * scanner.cfg.nm_per_pixel)
        results[pwr] = np.array(cd_curve)

    cd_min, cd_max = target_cd_nm * 0.90, target_cd_nm * 1.10
    nom_cd = results[4.6]
    valid_defocus = defocus_values[(nom_cd >= cd_min) & (nom_cd <= cd_max)]
    dof_nm = (valid_defocus[-1] - valid_defocus[0]) if len(valid_defocus) > 0 else 0.0

    fig, ax = plt.subplots(figsize=(10, 6))
    colors = plt.cm.plasma(np.linspace(0.15, 0.85, len(power_levels)))

    for pwr, color in zip(power_levels, colors):
        label = f"Мощность: {pwr:.1f} Вт" + (" (Номинал)" if pwr == 4.6 else "")
        ax.plot(defocus_values, results[pwr], label=label, color=color, linewidth=2.8 if pwr == 4.6 else 1.8)

    ax.axhspan(cd_min, cd_max, color='limegreen', alpha=0.15, label=f'Допуск CD ±10% ({cd_min:.0f}–{cd_max:.0f} нм)')
    ax.axhline(target_cd_nm, color='green', linestyle='--', linewidth=1, label=f'Целевой размер CD ({target_cd_nm:.0f} нм)')

    if dof_nm > 0:
        ax.axvline(valid_defocus[0], color='gray', linestyle=':', linewidth=1.5)
        ax.axvline(valid_defocus[-1], color='gray', linestyle=':', linewidth=1.5)
        ax.annotate(
            f'Глубина фокуса (DOF) = {dof_nm:.1f} нм\n(при 4.6 Вт)',
            xy=(0, cd_min + 1.5), ha='center', fontsize=10, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor='limegreen', alpha=0.9)
        )

    ax.set_title("Кривые Боссунга (Bossung Plot) и Окно Процесса EUV-сканера", fontsize=13)
    ax.set_xlabel("Расфокусировка по оси Z (нм)", fontsize=11)
    ax.set_ylabel("Ширина затвора транзистора — CD (нм)", fontsize=11)
    ax.set_ylim(20, 85)
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.legend(loc='lower center', ncol=2, fontsize=9)
    plt.tight_layout()
    plt.show()


def run_high_na_comparison():
    """Режим 3: Сравнение поколений ASML NXE (0.33 NA) и EXE:5000 (0.55 High-NA)."""
    cfg_nxe = OpticalSystemConfig("ASML NXE (0.33 NA)", na=0.33, anamorphic_ratio=1.0, central_obscuration=0.0)
    cfg_exe = OpticalSystemConfig("ASML EXE:5000 (0.55 High-NA)", na=0.55, anamorphic_ratio=2.0, central_obscuration=0.25)

    lens_nxe = AdvancedProjectionLens(cfg_nxe)
    lens_exe = AdvancedProjectionLens(cfg_exe)

    # Генерация суб-10нм тестового фотошаблона (CD = 8 нм, шаг = 16 нм)
    N, nm_px = 512, 0.5
    mask = np.zeros((N, N), dtype=float)
    cd_px, pitch_px = int(8.0 / nm_px), int(16.0 / nm_px)

    for i in range(6):
        x_start = 110 + i * pitch_px
        mask[70:210, x_start:x_start + cd_px] = 1.0

    mask[260:430, 120:120 + cd_px] = 1.0
    mask[260:260 + cd_px, 120:220] = 1.0
    mask[260:430, 260:260 + cd_px] = 1.0
    mask[430 - cd_px:430, 200:260 + cd_px] = 1.0
    mask[290:400, 340:340 + cd_px] = 1.0

    img_nxe_0, res_nxe_0 = lens_nxe.expose(mask, defocus_nm=0.0)
    img_exe_0, res_exe_0 = lens_exe.expose(mask, defocus_nm=0.0)
    defocus_test = 6.0
    img_nxe_df, res_nxe_df = lens_nxe.expose(mask, defocus_nm=defocus_test)
    img_exe_df, res_exe_df = lens_exe.expose(mask, defocus_nm=defocus_test)

    fig, axes = plt.subplots(2, 3, figsize=(15, 9))

    pupil_vis = np.zeros((N, N))
    pupil_vis[lens_exe.aperture] = 0.5
    pupil_vis[lens_nxe.aperture] += 0.5
    axes[0, 0].imshow(pupil_vis[150:362, 150:362], cmap='viridis')
    axes[0, 0].set_title("Зрачок оптики (Частотная плоскость)\nКруг: 0.33 NA | Эллипс с дырой: 0.55 High-NA", fontsize=10)
    axes[0, 0].axis('off')

    axes[0, 1].imshow(img_nxe_0, cmap='inferno', vmin=0, vmax=0.9)
    axes[0, 1].contour(mask, levels=[0.5], colors='white', linestyles='--', linewidths=0.8, alpha=0.6)
    if np.any(res_nxe_0):
        axes[0, 1].contour(res_nxe_0, levels=[0.5], colors='cyan', linewidths=1.5)
    axes[0, 1].set_title("NXE (0.33 NA) | Фокус = 0 нм\nПРОВАЛ: линии 8 нм слились", fontsize=10, color='crimson')
    axes[0, 1].axis('off')

    axes[0, 2].imshow(img_exe_0, cmap='inferno', vmin=0, vmax=0.9)
    axes[0, 2].contour(mask, levels=[0.5], colors='white', linestyles='--', linewidths=0.8, alpha=0.6)
    if np.any(res_exe_0):
        axes[0, 2].contour(res_exe_0, levels=[0.5], colors='limegreen', linewidths=1.5)
    axes[0, 2].set_title("EXE:5000 (0.55 High-NA) | Фокус = 0 нм\nУСПЕХ: разрешение структур 8 нм!", fontsize=10, color='green')
    axes[0, 2].axis('off')

    cross_y = 140
    x_nm = np.arange(100, 310) * nm_px
    axes[1, 0].plot(x_nm, mask[cross_y, 100:310] * 0.85, 'k--', alpha=0.5, label='Эталон маски (8 нм линии)')
    axes[1, 0].plot(x_nm, img_nxe_0[cross_y, 100:310], color='crimson', linewidth=2, label='NXE 0.33 NA (нет модуляции)')
    axes[1, 0].plot(x_nm, img_exe_0[cross_y, 100:310], color='limegreen', linewidth=2, label='EXE:5000 0.55 NA (высокий контраст)')
    axes[1, 0].axhline(0.32, color='blue', linestyle=':', label='Порог фоторезиста')
    axes[1, 0].set_title("Профиль интенсивности света (решетка 8 нм)", fontsize=10)
    axes[1, 0].set_xlabel("Координата на пластине (нм)")
    axes[1, 0].set_ylabel("Интенсивность")
    axes[1, 0].legend(fontsize=8, loc='upper right')
    axes[1, 0].grid(True, linestyle=':', alpha=0.6)

    axes[1, 1].imshow(img_nxe_df, cmap='inferno', vmin=0, vmax=0.9)
    axes[1, 1].contour(mask, levels=[0.5], colors='white', linestyles='--', linewidths=0.8, alpha=0.6)
    if np.any(res_nxe_df):
        axes[1, 1].contour(res_nxe_df, levels=[0.5], colors='cyan', linewidths=1.5)
    axes[1, 1].set_title(f"NXE (0.33 NA) | Расфокус = {defocus_test} нм\nМедленная деградация", fontsize=10)
    axes[1, 1].axis('off')

    axes[1, 2].imshow(img_exe_df, cmap='inferno', vmin=0, vmax=0.9)
    axes[1, 2].contour(mask, levels=[0.5], colors='white', linestyles='--', linewidths=0.8, alpha=0.6)
    if np.any(res_exe_df):
        axes[1, 2].contour(res_exe_df, levels=[0.5], colors='yellow', linewidths=1.5)
    axes[1, 2].set_title(f"EXE:5000 (0.55 High-NA) | Расфокус = {defocus_test} нм\nЦЕНА ПРОГРЕССА: малый DOF!", fontsize=10, color='darkorange')
    axes[1, 2].axis('off')

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    print("=== Симулятор EUV-литографического сканера ASML ===")
    print("1. Интерактивный дашборд (OPC, расфокус, мощность)")
    print("2. Построение кривых Боссунга (Bossung Plot & DOF)")
    print("3. Сравнение поколений: NXE (0.33 NA) vs EXE:5000 (0.55 High-NA)")

    choice = input("\nВыберите режим работы (1/2/3): ").strip()
    if choice == "1":
        run_interactive_dashboard()
    elif choice == "2":
        run_bossung_analysis()
    elif choice == "3":
        run_high_na_comparison()
    else:
        print("Неверный выбор. Запускаю интерактивный дашборд по умолчанию...")
        run_interactive_dashboard()

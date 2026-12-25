
ASML EUV Lithography Digital Twin

English | Русский

English

A multiphysics simulation of an Extreme Ultraviolet (EUV, λ = 13.5 nm) lithography scanner built in Python (NumPy, SciPy, Matplotlib).
This project models the end-to-end physical pipeline of semiconductor wafer exposure: from laser-produced tin plasma generation and Bragg mirror attenuation to Fourier optics diffraction, Optical Proximity Correction (OPC), and a comparative analysis of NXE (0.33 NA) vs. EXE:5000 (0.55 High-NA) systems.

Modeled Subsystems & Physics

1. LPP EUV Source (Laser-Produced Plasma):
	• Monte Carlo simulation of a 50 kHz pulsed laser system (50,000 shots/sec).
	• Dual-pulse sequence: a low-energy Pre-pulse flattens the liquid tin droplet into a disk, followed by a high-energy Main pulse vaporizing it into EUV-emitting plasma.
	• Closed-loop PI controller compensating for thermal and mechanical beam drift.
2. Bragg Reflector Optics:
	• Cascaded power attenuation across 11 multilayer Molybdenum/Silicon (Mo/Si) Bragg mirrors (R ≈ 70%, total optical train transmission efficiency ≈ 1.98%).
3. Twinscan Wafer Stage:
	• Simulation of residual focus error (Δ z) during active piezo-actuated topography compensation across a 300 mm silicon wafer.
4. Projection Optics, 2D FFT & OPC:
	• Aerial image formation modeled via 2D Fast Fourier Transform (2D FFT) bounded by the Numerical Aperture (NA) and defocused pupil phase aberration:
\(P(\rho )=A(\rho )\cdot \exp \left(i\cdot k\cdot \Delta z\cdot \rho ^{2}\right)\)
	• Optical Proximity Correction (OPC): Sub-resolution assist serifs added to photomask corners to mitigate diffraction corner rounding.
	• Edge Placement Error (EPE): Quantitative defect metrology computed using Euclidean Distance Transform (scipy.ndimage.distance_transform_edt).
5. Process Window (Bossung Plot) & High-NA (EXE:5000):
	• Bossung curve generation to evaluate Critical Dimension (CD) stability and Depth of Focus (DOF) across laser dose variations.
	• Side-by-side comparison of NXE (0.33 NA) and EXE:5000 (0.55 High-NA) anamorphic optics (4×/8× magnification with central obscuration) resolving 2 nm node features (CD = 8 nm, pitch = 16 nm).

### Simulation Results

#### 1. Interactive EUV Dashboard & OPC
![Interactive Dashboard](assets/dashboard.png)

#### 2. Bossung Plot & Process Window (DOF)
![Bossung Plot](assets/bossung.png)

#### 3. NXE (0.33 NA) vs. EXE:5000 (0.55 High-NA)
![High-NA Comparison](assets/high_na.png)

Quick Start


1. Clone the repository & install dependencies

bash
git clone https://github.com/psewdik-dev/asml-euv-simulator
cd asml-euv-simulator
pip install -r requirements.txt

2. Run the simulator

bash
python main.py

Select one of the three interactive simulation modes in the terminal:
• 1 — Interactive Dashboard: Real-time sliders for defocus Z, EUV wafer power, and live OPC toggling.
• 2 — Bossung Plot & Process Window: Evaluates gate width (CD) and Depth of Focus (DOF) within a ± 10% tolerance band.
• 3 — NXE vs. High-NA Comparison: Visualizes 0.55 NA anamorphic resolution vs. 0.33 NA diffraction limit on dense 8 nm line/space gratings.

Key Simulation Takeaways

• Diffraction Limit: At 8 nm CD (16 nm pitch), conventional 0.33 NA optics suffer complete contrast loss (lines merge), whereas 0.55 High-NA cleanly resolves the pattern.
• The High-NA Trade-off: Increasing Numerical Aperture to 0.55 shrinks the Depth of Focus proportionally to 1/NA² (by a factor of ~2.8), making wafer-leveling accuracy (Δ z ≤ 6 nm) critical to prevent pattern collapse.

Русский

Мультифизический симулятор ключевых подсистем экстремального ультрафиолетового (EUV, λ = 13.5 нм) литографического сканера ASML на Python (NumPy, SciPy, Matplotlib).
Проект моделирует сквозной физический цикл формирования топологии транзисторов на кремниевой пластине: от генерации плазмы каплями олова до дифракции света на фотошаблоне и сравнения систем NXE (0.33 NA) и EXE:5000 (0.55 High-NA).

Моделируемые подсистемы и физика

1. Источник излучения LPP (Laser-Produced Plasma):
	• Симуляция методом Монте-Карло работы лазера на частоте 50 кГц (50 000 импульсов/сек).
	• Двухимпульсная схема: слабый Pre-pulse сплющивает сферическую каплю олова в диск, мощный Main pulse испаряет её в плазму.
	• Контур обратной связи (PI-регулятор) для подавления теплового дрейфа оптики.
2. Зеркальная оптика Брэгга (Bragg Reflectors):
	• Расчет каскадного затухания мощности через 11 многослойных молибден-кремниевых (Mo/Si) зеркал (R ≈ 70%, итоговый КПД тракта ≈ 1.98%).
3. Архитектура столов Twinscan:
	• Моделирование остаточной ошибки фокусировки (Δ z) при активной пьезокомпенсации рельефа 300-мм кремниевой пластины.
4. Проекционная оптика, 2D БПФ и OPC:
	• Моделирование воздушного изображения (Aerial Image) через двумерное быстрое преобразование Фурье (2D FFT) с учетом ограничения числовой апертуры (NA) и фазовой аберрации дефокуса:
\(P(\rho )=A(\rho )\cdot \exp \left(i\cdot k\cdot \Delta z\cdot \rho ^{2}\right)\)
	• Optical Proximity Correction (OPC): добавление субволновых серифов («усиков») на углы фотошаблона для компенсации дифракционного скругления.
	• Расчет промышленной метрики брака EPE (Edge Placement Error) через евклидово преобразование расстояний (scipy.ndimage.distance_transform_edt).
5. Анализ окна процесса (Bossung Plot) и High-NA (EXE:5000):
	• Построение кривых Боссунга для определения глубины фокуса (DOF) при колебаниях мощности лазера.
	• Сравнение классического сканера NXE (0.33 NA) и новейшего EXE:5000 (0.55 High-NA) с анаморфным зрачком (4×/8×) и центральным затенением на структурах техпроцесса 2 нм (CD = 8 нм, шаг = 16 нм).

### Результаты симуляции

#### 1. Интерактивный дашборд и коррекция OPC
![Интерактивный дашборд](assets/dashboard.png)

#### 2. Кривые Боссунга и окно процесса (DOF)
![Кривые Боссунга](assets/bossung.png)

#### 3. Сравнение NXE (0.33 NA) и EXE:5000 (0.55 High-NA)
![Сравнение High-NA](assets/high_na.png)

Быстрый старт


1. Клонирование и установка зависимостей

bash
git clone https://github.com/psewdik-dev/asml-euv-simulator
cd asml-euv-simulator
pip install -r requirements.txt

2. Запуск симулятора
bash
python main.py

После запуска выберите один из трех интерактивных режимов в консоли:
• 1 — Интерактивный дашборд: управление расфокусом Z, мощностью EUV и переключение OPC в реальном времени.
• 2 — Кривые Боссунга: расчет ширины затвора (CD) и глубины фокуса (DOF) для допуска ± 10%.
• 3 — NXE vs. High-NA: визуализация работы анаморфной оптики 0.55 NA на плотных решетках с шагом 16 нм.

Ключевые выводы симуляции

• Дифракционный предел: На структурах с критическим размером 8 нм (шаг 16 нм) оптика 0.33 NA полностью теряет контраст, тогда как 0.55 High-NA уверенно разделяет линии.
• Цена высокого разрешения: Увеличение числовой апертуры до 0.55 уменьшает глубину фокуса пропорционально 1/NA² (почти в 2.8 раза), что делает рисунок крайне чувствительным к малейшим ошибкам позиционирования стола (Δ z ≤ 6 нм).

Tech Stack / Стек технологий

• Language: Python 3.10+
• Scientific Computing: NumPy, SciPy
• Visualization & UI: Matplotlib (Interactive Widgets)

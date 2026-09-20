# Ejercicio 1 — Reporte: separar los blobs y volver a elegir $k$

Notebook base: [01 K-medias.ipynb](https://colab.research.google.com/drive/1Gxd-E5S6yKPOUzLlTxp_ktSqM2JB5QL8?usp=sharing) (Géron, cap. 9).
Todo se corrió con `n_samples=2000`, `random_state=7` en `make_blobs` y
`random_state=42` en `KMeans`, sin tocar ningún otro hiperparámetro.

---

## 1. Configuración probada

Centros originales (Géron):

```python
blob_centers = np.array(
    [[ 0.2,  2.3],
     [-1.5,  2.3],
     [-2.8,  1.8],
     [-2.8,  2.8],
     [-2.8,  1.3]])
blob_std = np.array([0.4, 0.3, 0.1, 0.1, 0.1])
```

Centros que usé (versión modificada):

```python
blob_centers = np.array(
    [[ 0.2,  2.3],
     [-1.5,  2.3],
     [-1.8,  1.8],
     [-3.8,  2.8],
     [-6.8,  1.3]])
blob_std = np.array([0.4, 0.3, 0.1, 0.1, 0.1])
```

---

## 2. Resultados numéricos

### Géron (original)

| $k$ | Inercia $J$ | Caída respecto a $k-1$ | Silueta |
|---:|---:|---:|---:|
| 1 | 3534.8 | — | — |
| 2 | 1149.6 | 67.5 % | 0.5966 |
| 3 | 653.2 | 43.2 % | 0.5724 |
| **4** | **261.8** | **59.9 %** | **0.6885** |
| 5 | 219.4 | 16.2 % | 0.6353 |
| 6 | 169.3 | 22.9 % | 0.6020 |
| 7 | 141.8 | 16.2 % | 0.6074 |
| 8 | 119.2 | 15.9 % | 0.5580 |
| 9 | 102.5 | 14.0 % | 0.5670 |

Codo en $k = 4$ (última caída grande: 59.9 %; de 4 a 5 solo baja 16.2 %).
Silueta máxima también en $k = 4$ (0.6885).

### Mis centros

| $k$ | Inercia $J$ | Caída respecto a $k-1$ | Silueta |
|---:|---:|---:|---:|
| 1 | 12208.4 | — | — |
| 2 | 3452.0 | 71.7 % | 0.6575 |
| 3 | 1204.8 | 65.1 % | 0.7299 |
| **4** | **281.5** | **76.6 %** | **0.7863** |
| 5 | 198.2 | 29.6 % | 0.7028 |
| 6 | 156.3 | 21.1 % | 0.6535 |
| 7 | 128.6 | 17.7 % | 0.6612 |
| 8 | 109.6 | 14.8 % | 0.6543 |
| 9 | 97.8 | 10.8 % | 0.6510 |

**El codo y la silueta siguen en $k = 4$.** La separación mejoró (la silueta
en $k=4$ subió de 0.689 a 0.786, y la de $k=5$ de 0.635 a 0.703), pero el
óptimo no se movió a 5.

---

## 3 Preguntas

### 3.1 En los datos de Géron, ¿por qué el codo "prefiere" $k = 4$ si `make_blobs` usó 5 centros?

Porque dos de los cinco blobs están más cerca entre sí que su propio ancho:
$(-2.8,\,1.8)$ y $(-2.8,\,1.3)$ están a **0.50** cuando el umbral de separación
$2(\sigma_i+\sigma_j)$ es 0.40. Geométricamente son una sola nube, y la tabla de
contingencia con $k=4$ lo confirma

Por eso pasar de $k=4$ a $k=5$ solo parte una nube ya compacta y la inercia baja, menos que la caída. Esa caída pequeña **es** el
codo. La silueta coincide: 0.689 en $k=4$ contra 0.635 en $k=5$.

### 3.2 Con tus blobs separados, ¿el codo y la silueta coinciden en el mismo $k$? ¿Ese $k$ es 5?

**Coinciden, pero en $k = 4$, no en 5:** 

- codo: caída de 76.6 % al llegar a $k=4$, y solo 29.6 % de 4 a 5;
- silueta: máximo en $k=4$ con 0.7863, contra 0.7028 en $k=5$.

### 3.3 Si el codo sigue en 4, ¿qué te falta mover: distancia entre centros vs `blob_std`?

Hay que mover la distancia entre centros. Reducir
`blob_std` ayuda, pero por sí solo no cambia la decisión.

Dos blobs se ven como grupos distintos cuando la distancia
entre sus centros es grande comparada con lo anchos que son. La medida es:

$$\frac{\text{distancia entre centros}}{\sigma_i + \sigma_j} \gtrsim 2$$

En el par que se está fusionando el valor es $0.58 / 0.4 = 1.45$, o sea
menos de la mitad de lo necesario. Con ese número, k-means los va a seguir
juntando sin importar qué más ajuste.
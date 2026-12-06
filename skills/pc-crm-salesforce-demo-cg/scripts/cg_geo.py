"""Cuentas para Salesforce Maps: 30-40 puntos de venta con dirección de envío y facturación repartidos por la ciudad principal del país.

Los distritos/barrios llevan coordenadas aproximadas reales del centro; cada punto se desplaza unos cientos de metros
y recibe calle y número de ejemplo (las direcciones son ficticias: avisarlo siempre). Países: PE, MX, AR, CL, CO, PA.
"""
import random

COUNTRY_NAME = {'PE': 'Peru', 'MX': 'Mexico', 'AR': 'Argentina', 'CL': 'Chile', 'CO': 'Colombia', 'PA': 'Panama'}
CITY_DEFAULT = {'PE': 'Lima', 'MX': 'Ciudad de México', 'AR': 'Buenos Aires', 'CL': 'Santiago', 'CO': 'Bogotá', 'PA': 'Ciudad de Panamá'}

# (distrito, lat, lng, código postal aproximado o None)
AREAS = {
    'PE': [('Miraflores', -12.1211, -77.0297, '15074'), ('San Isidro', -12.0977, -77.0365, '15036'), ('Santiago de Surco', -12.1450, -76.9917, '15038'),
           ('La Molina', -12.0850, -76.9100, '15024'), ('San Borja', -12.1070, -76.9990, '15037'), ('Barranco', -12.1497, -77.0219, '15063'),
           ('Jesús María', -12.0700, -77.0510, '15072'), ('Lince', -12.0850, -77.0340, '15046'), ('Magdalena del Mar', -12.0900, -77.0720, '15076'),
           ('San Miguel', -12.0780, -77.0900, '15088'), ('Pueblo Libre', -12.0750, -77.0640, '15084'), ('Breña', -12.0560, -77.0500, '15082'),
           ('Lima', -12.0464, -77.0428, '15001'), ('La Victoria', -12.0650, -77.0150, '15018'), ('Surquillo', -12.1120, -77.0120, '15047'),
           ('San Juan de Miraflores', -12.1550, -76.9700, '15801'), ('Chorrillos', -12.1700, -77.0100, '15067'), ('Villa El Salvador', -12.2100, -76.9400, '15842'),
           ('Ate', -12.0260, -76.9170, '15022'), ('San Juan de Lurigancho', -12.0000, -77.0080, '15401'), ('Los Olivos', -11.9900, -77.0700, '15301'),
           ('San Martín de Porres', -12.0100, -77.0900, '15102'), ('Callao', -12.0560, -77.1180, '07001')],
    'MX': [('Polanco', 19.4326, -99.1950, None), ('Roma Norte', 19.4194, -99.1620, None), ('Condesa', 19.4110, -99.1730, None), ('Coyoacán', 19.3467, -99.1617, None),
           ('Del Valle', 19.3870, -99.1700, None), ('Narvarte', 19.3950, -99.1550, None), ('Iztapalapa', 19.3550, -99.0600, None), ('Tlalpan', 19.2900, -99.1650, None),
           ('Azcapotzalco', 19.4870, -99.1840, None), ('Gustavo A. Madero', 19.4820, -99.1130, None), ('Benito Juárez', 19.3700, -99.1600, None), ('Santa Fe', 19.3590, -99.2590, None)],
    'AR': [('Palermo', -34.5810, -58.4290, None), ('Recoleta', -34.5880, -58.3970, None), ('Belgrano', -34.5620, -58.4560, None), ('Caballito', -34.6190, -58.4440, None),
           ('Almagro', -34.6070, -58.4200, None), ('Flores', -34.6280, -58.4630, None), ('Villa Urquiza', -34.5730, -58.4880, None), ('San Telmo', -34.6210, -58.3720, None),
           ('Barracas', -34.6420, -58.3680, None), ('Villa Crespo', -34.5990, -58.4380, None), ('Núñez', -34.5440, -58.4640, None), ('Boedo', -34.6300, -58.4170, None)],
    'CL': [('Providencia', -33.4250, -70.6110, None), ('Las Condes', -33.4080, -70.5670, None), ('Ñuñoa', -33.4560, -70.5970, None), ('Santiago Centro', -33.4489, -70.6693, None),
           ('La Florida', -33.5220, -70.5990, None), ('Maipú', -33.5100, -70.7580, None), ('San Miguel', -33.4970, -70.6510, None), ('Independencia', -33.4180, -70.6640, None),
           ('Recoleta', -33.4050, -70.6450, None), ('Vitacura', -33.3900, -70.5740, None), ('Puente Alto', -33.6100, -70.5760, None), ('Estación Central', -33.4570, -70.6830, None)],
    'CO': [('Chapinero', 4.6486, -74.0628, None), ('Usaquén', 4.7110, -74.0300, None), ('Suba', 4.7420, -74.0840, None), ('Kennedy', 4.6280, -74.1500, None),
           ('Teusaquillo', 4.6360, -74.0820, None), ('Fontibón', 4.6700, -74.1450, None), ('Engativá', 4.7060, -74.1100, None), ('Bosa', 4.6050, -74.1900, None),
           ('Barrios Unidos', 4.6700, -74.0700, None), ('Puente Aranda', 4.6200, -74.1150, None), ('Santa Fe', 4.6050, -74.0680, None), ('Ciudad Bolívar', 4.5500, -74.1600, None)],
    'PA': [('Bella Vista', 8.9810, -79.5290, None), ('El Cangrejo', 8.9900, -79.5260, None), ('San Francisco', 8.9930, -79.5090, None), ('Obarrio', 8.9840, -79.5240, None),
           ('Costa del Este', 9.0000, -79.4650, None), ('Juan Díaz', 9.0300, -79.4400, None), ('Pueblo Nuevo', 9.0050, -79.4900, None), ('Betania', 9.0180, -79.5300, None),
           ('Río Abajo', 9.0100, -79.5070, None), ('Parque Lefevre', 9.0200, -79.4850, None), ('San Miguelito', 9.0400, -79.5000, None), ('Tocumen', 9.0700, -79.3800, None),
           ('Calidonia', 8.9650, -79.5400, None), ('Chorrillo', 8.9500, -79.5470, None), ('Villa Lucre', 9.0100, -79.4650, None), ('Pacora', 9.0800, -79.2900, None),
           ('Arraiján', 8.9500, -79.6600, None), ('La Chorrera', 8.8800, -79.7800, None)],
}

STREETS = {
    'PE': ['Av. Arequipa', 'Av. Javier Prado', 'Av. Benavides', 'Av. La Marina', 'Av. Brasil', 'Av. Universitaria', 'Av. Angamos', 'Av. Larco',
           'Av. Salaverry', 'Av. Venezuela', 'Av. Petit Thouars', 'Av. Tomás Marsano', 'Av. Primavera', 'Av. Los Próceres', 'Jr. Huancavelica', 'Calle Los Pinos'],
    'MX': ['Av. Insurgentes Sur', 'Av. Revolución', 'Calzada de Tlalpan', 'Av. Universidad', 'Eje Central', 'Av. Chapultepec', 'Av. Cuauhtémoc', 'Calle Durango'],
    'AR': ['Av. Santa Fe', 'Av. Rivadavia', 'Av. Cabildo', 'Av. Corrientes', 'Av. Juan B. Justo', 'Av. San Martín', 'Calle Thames', 'Av. Directorio'],
    'CL': ['Av. Providencia', 'Av. Irarrázaval', 'Av. Apoquindo', 'Av. Vicuña Mackenna', 'Av. Independencia', 'Av. Pajaritos', 'Calle Bandera', 'Av. Matta'],
    'PA': ['Vía España', 'Vía Brasil', 'Calle 50', 'Av. Balboa', 'Av. Perú', 'Vía Transístmica', 'Av. Ricardo J. Alfaro', 'Calle Uruguay'],
    'CO': ['Carrera 7', 'Calle 72', 'Avenida Boyacá', 'Carrera 30', 'Calle 80', 'Avenida Caracas', 'Calle 100', 'Carrera 68'],
}

NAME_WORDS = {
    'PE': ['Los Andes', 'Santa Rosa', 'El Sol', 'San Martín', 'Don Lucho', 'La Esquina', 'Mi Barrio', 'Doña Carmen', 'El Inca', 'Nuevo Horizonte', 'La Perla', 'San Judas',
           'Villa Real', 'El Paraíso', 'Las Palmeras', 'Don Pepe', 'Cusco', 'La Merced', 'Mar Azul', 'El Mirador', 'Sol de Oro', 'Las Flores', 'Los Olivos', 'Primavera',
           'El Rosal', 'Alto Perú', 'La Unión', 'Santa Ana', 'Don Manuel', 'El Chasqui', 'Costa Verde', 'San Antonio', 'Luna Nueva', 'La Favorita', 'Pachacútec', 'Mi Casita',
           'Los Jazmines', 'El Roble', 'Doña Rosa', 'La Estrella'],
}
NAME_WORDS_DEFAULT = ['Central', 'Del Centro', 'La Esquina', 'Don José', 'Doña María', 'El Sol', 'Mi Barrio', 'Los Pinos', 'San Miguel', 'Santa Rosa', 'La Estrella', 'El Roble',
                      'Las Flores', 'Primavera', 'Nuevo Día', 'La Unión', 'El Mirador', 'San Antonio', 'Del Parque', 'Villa Real', 'Los Andes', 'Sol de Oro', 'La Perla', 'Mar Azul',
                      'El Paraíso', 'Don Pedro', 'Doña Rosa', 'La Favorita', 'Los Olivos', 'San Judas', 'Luna Nueva', 'El Rosal', 'Santa Ana', 'Mi Casita', 'Alto Valle', 'La Merced',
                      'Los Jazmines', 'Costa Azul', 'El Faro', 'La Plaza']


def generate(country, count, giros, brand, prefix, city=None, seed=7, customer_ratio=0.3):
    """Devuelve `count` dicts {name, giro, kind('Customer'|'Prospect'), street, city, district, postal, lat, lng, country, number}."""
    areas = AREAS.get(country) or AREAS['PE']
    streets = STREETS.get(country) or STREETS['PE']
    words = list(NAME_WORDS.get(country) or NAME_WORDS_DEFAULT)
    city = city or CITY_DEFAULT.get(country, 'Lima')
    rnd = random.Random(seed)
    rnd.shuffle(words)
    out = []
    for i in range(count):
        dist, lat, lng, postal = areas[i % len(areas)]
        giro = giros[i % len(giros)]
        word = words[i % len(words)]
        out.append({'name': f'{giro} {word}'[:70], 'giro': giro, 'kind': 'Customer' if rnd.random() < customer_ratio else 'Prospect',
                    'street': f'{rnd.choice(streets)} {rnd.randint(100, 2900)}', 'city': city if dist != city else dist, 'district': dist,
                    'postal': postal, 'lat': round(lat + rnd.uniform(-0.0045, 0.0045), 6), 'lng': round(lng + rnd.uniform(-0.0045, 0.0045), 6),
                    'country': COUNTRY_NAME.get(country, country), 'number': f'MAP-{prefix}-{i + 1:03d}'})
    return out


if __name__ == '__main__':
    import json
    for r in generate('PE', 5, ['Bodega', 'Minimarket'], 'Kativa', 'KAT'):
        print(json.dumps(r, ensure_ascii=False))

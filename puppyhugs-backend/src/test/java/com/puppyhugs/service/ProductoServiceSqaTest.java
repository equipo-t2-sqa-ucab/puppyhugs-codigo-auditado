package com.puppyhugs.service;

import com.puppyhugs.model.Producto;
import com.puppyhugs.repository.ProductoRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** Pruebas UNITARIAS aisladas: no usan archivos JSON, servidor HTTP ni contexto Spring. */
@ExtendWith(MockitoExtension.class)
class ProductoServiceSqaTest {

    @Mock
    private ProductoRepository productoRepository;

    @InjectMocks
    private ProductoService productoService;

    private Producto producto() {
        Producto p = new Producto();
        p.setNombre("Correa de prueba");
        p.setCodigoInterno("SQA-UNIT-001");
        return p;
    }

    @Test
    void registraProductoCuandoNombreYCodigoSonUnicos() {
        Producto p = producto();
        when(productoRepository.findByNombre(p.getNombre())).thenReturn(Optional.empty());
        when(productoRepository.findByCodigoInterno(p.getCodigoInterno())).thenReturn(Optional.empty());
        when(productoRepository.save(p)).thenReturn(p);

        assertSame(p, productoService.registrarProducto(p));
        verify(productoRepository).save(p);
    }

    @Test
    void rechazaProductoConNombreDuplicado() {
        Producto p = producto();
        when(productoRepository.findByNombre(p.getNombre())).thenReturn(Optional.of(new Producto()));

        assertThrows(IllegalStateException.class, () -> productoService.registrarProducto(p));
        verify(productoRepository, never()).save(p);
    }

    @Test
    void rechazaProductoConCodigoDuplicado() {
        Producto p = producto();
        when(productoRepository.findByNombre(p.getNombre())).thenReturn(Optional.empty());
        when(productoRepository.findByCodigoInterno(p.getCodigoInterno())).thenReturn(Optional.of(new Producto()));

        assertThrows(IllegalStateException.class, () -> productoService.registrarProducto(p));
        verify(productoRepository, never()).save(p);
    }
}

package com.puppyhugs.service;

import com.puppyhugs.model.Cliente;
import com.puppyhugs.repository.ClienteRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** Pruebas UNITARIAS de reglas de registro con credenciales exclusivamente sintéticas. */
@ExtendWith(MockitoExtension.class)
class ClienteServiceSqaTest {

    @Mock
    private ClienteRepository clienteRepository;

    @InjectMocks
    private ClienteService clienteService;

    private Cliente cliente() {
        Cliente c = new Cliente();
        c.setCorreoElectronico("prueba@sqa.invalid");
        c.setPassword("SOLO_PRUEBA_SINTETICA_2026");
        return c;
    }

    @Test
    void rechazaRegistroSinCorreo() {
        Cliente c = cliente();
        c.setCorreoElectronico("  ");

        assertThrows(IllegalArgumentException.class, () -> clienteService.registrarCliente(c));
        verify(clienteRepository, never()).save(c);
    }

    @Test
    void asignaRolClientePorDefecto() {
        Cliente c = cliente();
        when(clienteRepository.findByCorreoElectronico(c.getCorreoElectronico())).thenReturn(Optional.empty());
        when(clienteRepository.save(c)).thenReturn(c);

        assertSame(c, clienteService.registrarCliente(c));
        assertEquals("ROL_CLIENTE", c.getRol());
        verify(clienteRepository).save(c);
    }

    @Test
    void rechazaRegistroConCorreoDuplicado() {
        Cliente c = cliente();
        when(clienteRepository.findByCorreoElectronico(c.getCorreoElectronico())).thenReturn(Optional.of(new Cliente()));

        assertThrows(IllegalArgumentException.class, () -> clienteService.registrarCliente(c));
        verify(clienteRepository, never()).save(c);
    }
}

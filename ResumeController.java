import org.springframework.http.*;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;

@RestController
@RequestMapping("/api")
public class ResumeController {

    @PostMapping("/analyze")
    public ResponseEntity<String> analyzeResume(@RequestParam("file") MultipartFile file) throws IOException {

        String pythonUrl = "http://127.0.0.1:5000/analyze";

        RestTemplate restTemplate = new RestTemplate();

        // request body
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

        body.add("file", new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename();
            }
        });

        // headers
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);

        // request entity
        HttpEntity<MultiValueMap<String, Object>> requestEntity =
                new HttpEntity<>(body, headers);

        // send request to Python
        ResponseEntity<String> response =
                restTemplate.postForEntity(pythonUrl, requestEntity, String.class);

        return ResponseEntity.ok(response.getBody());
    }
}